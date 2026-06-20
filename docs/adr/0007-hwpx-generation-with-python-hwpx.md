# HWPX 생성 라이브러리 = python-hwpx

HWPX 초안 생성에 **python-hwpx**(airmang, Apache-2.0, 순수 Python)를 사용한다.
서버형 웹앱(Python+FastAPI)이라 한글 프로그램 GUI에 의존하는 COM 자동화(pyhwpx)는
무인 서버에서 불안정하고 유료 한글 라이선스가 필요하므로 배제했다. python-hwpx는
한글 설치 없이 `HwpxDocument.new()` + 표/필드 채움으로 서식을 처음부터 조립할 수 있어
크로스플랫폼·CI 친화적이다. 단 원본 PDF의 정교한 레이아웃 100% 재현은 목표가 아니며
(ADR-0002와 일치), 완성본에서 파악한 서식 구조(서식2-1~2-6, 붙임)를 내용 중심으로 재현한다.

## Considered Options
- **한글 COM 자동화(pyhwpx/win32com, FileOpenPDF→SaveAs HWPX)**: 레이아웃 보존 우수하나
  Windows+유료 한글 필수, 서버 GUI 자동화 불안정 — 기각.
- **raw ZIP+XML 수작업**: 네임스페이스·글자/문단모양 ID 참조가 복잡해 난이도 매우 높음 — 기각.

## Consequences
- PDF가 스캔 이미지가 아닌 텍스트 PDF라 추출(pdfplumber/PyMuPDF)이 용이.
- 레이아웃 미세 차이는 담당자 검토(HITL)·후속 보정 대상.
