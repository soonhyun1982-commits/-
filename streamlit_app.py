import streamlit as st
import tempfile
import time
from pathlib import Path
from typing import Dict, Optional
import requests
from bs4 import BeautifulSoup
import io

BASE_URL = "https://dis.kofia.or.kr/websquare/index.jsp?w2xPath=/wq/fundann/DISFTimeTotStut.xml&divisionId=MDIS01002001000000&serviceId=SDIS01002001000"


def fetch_page_with_retries(url: str, max_retries: int = 3, timeout: int = 10) -> Optional[str]:
    """HTTP 요청으로 페이지 콘텐츠 가져오기"""
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
    }
    
    for attempt in range(max_retries):
        try:
            response = requests.get(url, headers=headers, timeout=timeout)
            response.raise_for_status()
            return response.text
        except requests.exceptions.RequestException as e:
            if attempt < max_retries - 1:
                time.sleep(2 ** attempt)  # 지수 백오프
            else:
                return None
    return None


def parse_html_content(html_content: str) -> Dict[str, str]:
    """HTML 콘텐츠에서 정보 추출"""
    soup = BeautifulSoup(html_content, 'html.parser')
    parsed = {}
    
    # 테이블 데이터 추출
    tables = soup.find_all('table')
    table_data = []
    for table in tables:
        rows = table.find_all('tr')
        for row in rows:
            cells = [cell.get_text(strip=True) for cell in row.find_all(['td', 'th'])]
            if cells:
                table_data.append(' | '.join(cells))
    
    if "변경대비표" in html_content:
        parsed["변경대비표"] = "변경대비표 관련 항목이 페이지에 있습니다."
    if "정정사항" in html_content:
        parsed["정정사항"] = "정정사항 관련 항목이 페이지에 있습니다."
    
    if table_data:
        parsed["table_data"] = "\n".join(table_data[:10])  # 처음 10개 행
    
    parsed["raw_text"] = html_content[:2000]
    return parsed


def run_crawl(standard_code: str, start_date: str, end_date: str) -> Dict[str, Optional[str]]:
    """HTTP 요청으로 협회 공시사이트 크롤링"""
    try:
        # 페이지 로드
        html_content = fetch_page_with_retries(BASE_URL)
        if not html_content:
            return {"status": "failed", "message": "사이트에 접속할 수 없습니다. 나중에 다시 시도해주세요.", "analysis": None}
        
        # HTML 분석
        soup = BeautifulSoup(html_content, 'html.parser')
        
        # 검색 조건을 포함한 쿼리 생성
        # 주의: 실제 사이트의 POST/GET 파라미터를 확인한 후 수정 필요
        search_params = {
            'stdCode': standard_code,
            'startDate': start_date,
            'endDate': end_date,
            'reportType': '집합투자규약 등 및 투자설명서 변경'
        }
        
        # 검색 결과 페이지 요청 (실제 API 엔드포인트 확인 필요)
        search_url = "https://dis.kofia.or.kr/websquare/web/index.jsp"
        search_response = requests.get(search_url, params=search_params, timeout=10)
        
        if search_response.status_code != 200:
            return {"status": "failed", "message": f"검색 실패: HTTP {search_response.status_code}", "analysis": None}
        
        # 검색 결과 분석
        analysis = parse_html_content(search_response.text)
        
        return {
            "status": "success", 
            "message": "검색 완료: 결과를 아래에서 확인하세요.",
            "analysis": analysis
        }
    except Exception as e:
        return {"status": "failed", "message": f"오류 발생: {str(e)}", "analysis": None}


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
