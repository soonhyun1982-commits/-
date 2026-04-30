import streamlit as st
import tempfile
import time
from pathlib import Path
from typing import Dict, Optional

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager

BASE_URL = "https://dis.kofia.or.kr/websquare/index.jsp?w2xPath=/wq/fundann/DISFTimeTotStut.xml&divisionId=MDIS01002001000000&serviceId=SDIS01002001000"


def build_chrome_driver(download_dir: str) -> webdriver.Chrome:
    options = Options()
    options.add_argument("--headless=new")
    options.add_argument("--disable-gpu")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    prefs = {
        "download.default_directory": download_dir,
        "download.prompt_for_download": False,
        "download.directory_upgrade": True,
        "safebrowsing.enabled": True,
    }
    options.add_experimental_option("prefs", prefs)
    driver = webdriver.Chrome(ChromeDriverManager().install(), options=options)
    driver.set_window_size(1280, 1024)
    return driver


def wait_for_clickable(driver: webdriver.Chrome, by, selector, timeout=20):
    return WebDriverWait(driver, timeout).until(
        EC.element_to_be_clickable((by, selector))
    )


def wait_for_presence(driver: webdriver.Chrome, by, selector, timeout=20):
    return WebDriverWait(driver, timeout).until(
        EC.presence_of_element_located((by, selector))
    )


def parse_downloaded_file(file_path: str) -> Dict[str, str]:
    text = Path(file_path).read_text(encoding="utf-8", errors="ignore")
    parsed = {}
    if "변경대비표" in text:
        parsed["변경대비표"] = "변경대비표 관련 항목이 파일에 있습니다."
    if "정정사항" in text:
        parsed["정정사항"] = "정정사항 관련 항목이 파일에 있습니다."
    parsed["raw_text"] = text[:5000]
    return parsed


def run_crawl(standard_code: str, start_date: str, end_date: str) -> Dict[str, Optional[str]]:
    with tempfile.TemporaryDirectory() as download_dir:
        driver = build_chrome_driver(download_dir)
        try:
            driver.get(BASE_URL)
            time.sleep(1)
            plus_button = wait_for_clickable(driver, By.XPATH, "//button[contains(@onclick,'selRstType')] | //a[contains(@onclick,'selRstType')]")
            plus_button.click()
            time.sleep(0.8)
            option_button = wait_for_clickable(driver, By.XPATH, "//span[contains(text(),'집합투자규약 등 및 투자설명서 변경') or contains(text(),'집합투자규약 등 및 투자설명서 변경')]/ancestor::button | //td[contains(text(),'집합투자규약 등 및 투자설명서 변경')]")
            option_button.click()
            time.sleep(0.8)
            standard_code_radio = wait_for_clickable(driver, By.XPATH, "//input[@type='radio' and @value='std_code'] | //label[contains(text(),'표준코드')]/preceding-sibling::input")
            standard_code_radio.click()
            code_input = wait_for_presence(driver, By.XPATH, "//input[@id='standardCode'] | //input[contains(@name,'stdCode')] | //input[contains(@id,'stdCd') or contains(@name,'stdCd')]")
            code_input.clear()
            code_input.send_keys(standard_code)
            start_input = wait_for_presence(driver, By.XPATH, "//input[contains(@id,'startDate') or contains(@name,'startDt') or contains(@name,'fromDate')]"
            )
            end_input = wait_for_presence(driver, By.XPATH, "//input[contains(@id,'endDate') or contains(@name,'endDt') or contains(@name,'toDate')]"
            )
            start_input.clear()
            start_input.send_keys(start_date)
            end_input.clear()
            end_input.send_keys(end_date)
            search_button = wait_for_clickable(driver, By.XPATH, "//button[contains(text(),'조회') or contains(@title,'조회')] | //a[contains(text(),'조회')]")
            search_button.click()
            time.sleep(2)
            result_row = wait_for_clickable(driver, By.XPATH, "//div[contains(@class,'grid')]//tr[1] | //table[contains(@class,'search')]//tr[2] | //tbody/tr[1]")
            result_row.click()
            time.sleep(1)
            popup_button = wait_for_clickable(driver, By.XPATH, "//button[contains(text(),'상세') or contains(@title,'상세') or contains(@onclick,'openPopup')] | //a[contains(text(),'상세')]" )
            popup_button.click()
            time.sleep(2)
            download_button = wait_for_clickable(driver, By.XPATH, "//button[contains(text(),'다운') or contains(@title,'다운') or contains(@onclick,'download')] | //a[contains(text(),'다운')]")
            download_button.click()
            time.sleep(5)
            latest_file = None
            for candidate in Path(download_dir).iterdir():
                if candidate.is_file():
                    latest_file = candidate
            if latest_file is None:
                return {"status": "failed", "message": "다운로드 파일을 찾을 수 없습니다.", "analysis": None}
            analysis = parse_downloaded_file(str(latest_file))
            return {"status": "success", "message": f"다운로드 완료: {latest_file.name}", "analysis": analysis}
        finally:
            driver.quit()


def main():
    st.set_page_config(page_title="자산보관보고서 Agent", layout="wide")
    st.title("자산보관보고서 자동화 에이전트")

    st.markdown(
        "이 에이전트는 KOFIA 협회 공시사이트에서 표준코드와 조회기간을 입력해 보고서를 검색하고, 상세 변경내용을 다운로드합니다."
    )

    with st.form("crawl_form"):
        standard_code = st.text_input("표준코드 (12자리 영숫자)", max_chars=12)
        start_date = st.text_input("조회 시작일 (YYYYMMDD)")
        end_date = st.text_input("조회 종료일 (YYYYMMDD)")
        submitted = st.form_submit_button("자료 수집 시작")

    if submitted:
        if len(standard_code) != 12 or not standard_code.isalnum():
            st.error("표준코드는 12자리 영숫자여야 합니다.")
            return
        if len(start_date) != 8 or len(end_date) != 8 or not (start_date.isdigit() and end_date.isdigit()):
            st.error("조회기간은 YYYYMMDD 형식으로 입력해야 합니다.")
            return

        with st.spinner("크롤링 중입니다. 브라우저 자동화가 실행됩니다..."):
            result = run_crawl(standard_code, start_date, end_date)

        if result["status"] == "success":
            st.success(result["message"])
            analysis = result["analysis"]
            st.subheader("다운로드된 파일 분석 결과")
            if analysis:
                for key, value in analysis.items():
                    st.markdown(f"**{key}**: {value}")
            else:
                st.info("파일 분석 결과를 찾을 수 없습니다.")
        else:
            st.error(result.get("message", "크롤링에 실패했습니다."))


if __name__ == "__main__":
    main()
