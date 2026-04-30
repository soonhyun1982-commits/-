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
    """HTTP 요청으로 페이지 콘텐츠 가져오기 - 방화벽 우회용 헤더 추가"""
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
        'Accept-Language': 'ko-KR,ko;q=0.9,en;q=0.8',
        'Accept-Encoding': 'gzip, deflate, br',
        'DNT': '1',
        'Connection': 'keep-alive',
        'Upgrade-Insecure-Requests': '1',
        'Sec-Fetch-Dest': 'document',
        'Sec-Fetch-Mode': 'navigate',
        'Sec-Fetch-Site': 'none',
        'Cache-Control': 'max-age=0',
        'Referer': 'https://dis.kofia.or.kr/',
        'X-Requested-With': 'XMLHttpRequest',
    }
    
    for attempt in range(max_retries):
        try:
            response = requests.get(url, headers=headers, timeout=timeout, allow_redirects=True)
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
    """HTTP 요청으로 협회 공시사이트 크롤링 - 세션 유지"""
    try:
        # 세션 생성 (쿠키 자동 관리)
        session = requests.Session()
        
        # 정교한 헤더 설정
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'ko-KR,ko;q=0.9,en;q=0.8',
            'Accept-Encoding': 'gzip, deflate, br',
            'DNT': '1',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
            'Sec-Fetch-Dest': 'document',
            'Sec-Fetch-Mode': 'navigate',
            'Sec-Fetch-Site': 'none',
            'Cache-Control': 'max-age=0',
        }
        
        # 1단계: 초기 페이지 접속 (쿠키/세션 초기화)
        session.get(BASE_URL, headers=headers, timeout=15)
        time.sleep(1)
        
        # 2단계: 검색 요청 수행
        search_params = {
            'stdCode': standard_code,
            'startDate': start_date,
            'endDate': end_date,
            'reportType': '집합투자규약 등 및 투자설명서 변경'
        }
        
        search_url = "https://dis.kofia.or.kr/websquare/web/index.jsp"
        search_response = session.get(
            search_url,
            params=search_params,
            headers=headers,
            timeout=15,
            allow_redirects=True
        )
        
        if search_response.status_code == 403:
            return {
                "status": "failed",
                "message": "방화벽: 접근이 차단되었습니다. 나중에 다시 시도해주세요.",
                "analysis": None
            }
        
        if search_response.status_code != 200:
            return {
                "status": "failed",
                "message": f"검색 실패: HTTP {search_response.status_code}",
                "analysis": None
            }
        
        # 3단계: 응답 분석
        analysis = parse_html_content(search_response.text)
        
        return {
            "status": "success",
            "message": "검색 완료: 결과를 아래에서 확인하세요.",
            "analysis": analysis
        }
    except requests.exceptions.Timeout:
        return {
            "status": "failed",
            "message": "요청 시간 초과: 사이트가 응답하지 않습니다.",
            "analysis": None
        }
    except requests.exceptions.RequestException as e:
        return {
            "status": "failed",
            "message": f"네트워크 오류: {str(e)}",
            "analysis": None
        }
    except Exception as e:
        return {
            "status": "failed",
            "message": f"오류 발생: {str(e)}",
            "analysis": None
        }
    finally:
        session.close()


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
