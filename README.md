# 자산보관보고서 Agent

이 프로젝트는 Streamlit을 이용해 KOFIA 협회 공시사이트에서 표준코드와 조회기간을 입력받아 보고서를 자동 수집하는 에이전트입니다.

## 변경사항 (v1.1)

- **Selenium → HTTP 요청 기반으로 변경**: Streamlit Cloud 배포 호환성 개선
- 더 가벼운 의존성으로 빠른 배포 가능
- BeautifulSoup을 이용한 HTML 파싱

## 사용 방법

1. Python 환경을 준비합니다.
2. `requirements.txt`를 설치합니다:
   ```bash
   pip install -r requirements.txt
   ```
3. Streamlit 앱을 실행합니다:
   ```bash
   streamlit run streamlit_app.py
   ```

## 입력 항목

- 표준코드: 12자리 영숫자
- 조회기간: `YYYYMMDD` 형식의 시작일과 종료일

## 동작 흐름

1. 협회 공시사이트에 접속
2. 보고서 유형에서 `집합투자규약 등 및 투자설명서 변경` 선택
3. 표준코드로 검색
4. 기간 설정 후 조회
5. 결과 행 클릭 후 상세 팝업 열기
6. 상세 화면에서 다운로드 수행
7. 다운로드 파일에서 `변경대비표` 혹은 `정정사항` 항목을 분석

## 추가 정보

크롤링 코드를 완성하려면 아래 정보가 필요합니다:

- 정확한 HTML 요소의 `id`, `name`, `class`, 또는 XPath
- 상세 팝업에서 다운로드 버튼 위치
- 다운로드 파일 형식 (PDF, XLS, HWP 등)
- 결과 파일에서 추출할 항목 이름과 필요한 출력 형태

## 배포

1. GitHub 저장소를 생성하고 이 폴더를 푸시합니다.
2. Streamlit Cloud 또는 다른 호스팅 서비스를 연결하여 배포합니다.
