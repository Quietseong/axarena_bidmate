# P8 설계 — 서약·위임 boilerplate 폼

- 상태: 설계 승인 대기 → 구현 계획(writing-plans)
- 일자: 2026-06-20
- 관련: ADR-0007(python-hwpx), ADR-0008(슬롯 기반 출력), `render/hwpx_renderer.py`(제안서 렌더), `slots.py`/`draft.py`

## 1. 배경

현재 렌더러(`hwpx_renderer.py`)는 **제안서**(일반현황·인력·실적·재무·연혁·제재)를 생성한다.
실제 입찰 제출물은 제안서와 별개로 **`입찰등록서류`** 묶음(입찰참가신청서·위임장·청렴서약서·사용인감계·개인정보동의서 등)을 포함하는데, 이 폼들은 아직 미구현이다.

샘플1 자료 분석에서 확인된 사실:

1. **완성본.pdf에는 서약/위임 폼이 없다.** 제출 완성본은 제안내용만 담고, 서약/위임은 별도 `입찰등록서류`로 제출됨. → **정답 완성본이 없어** 검증은 구조적(슬롯 채움 + `[확인 필요]`)이어야 한다.
2. **boilerplate 본문이 공고-특정적이다.** 청렴서약서가 발주처("(재)경북테크노파크")·용역명·제한기간(2년/1년)을 본문에 포함. ADR-0008의 "회사명·날짜 치환 상수" 가정보다 본문 의존 변수가 많다.
3. 데이터 슬롯은 이미 존재: `CompanyInfo`(회사명·대표자·사업자번호·주소·전화), `Agent`(DB6_대리인). `Requirements`엔 용역명만 있고 발주처는 없음.

## 2. 결정 (브레인스토밍 합의)

| # | 결정 | 근거 |
|---|---|---|
| D1 | **스코프 = 서약·위임 폼만**. HWPX 레이아웃 충실도(Option 3, 임의 서식 자동재현)는 분리·연기 | Option 3는 대형 연구성 기능, ADR-0007이 100% 충실도를 이미 비목표로 둠. YAGNI |
| D2 | **폼 = 위임장(서식1-2) + 청렴계약이행서약서(서식1-3) 2종** | '서약·위임'에 가장 정확히 대응, 데이터 슬롯 이미 존재. 패턴 확립 후 확장 가능 |
| D3 | **본문 = 내장 일반 템플릿 + 슬롯 치환** | 서식 업로드 없이 동작·결정적, 보류한 Option 3 파싱과 충돌 없음. 결과는 검토용 초안→HITL 확정 |
| D4 | **출력 = 별도 파일** `out/입찰등록서류_초안.hwpx` | 실제 제출 구조(제안서/입찰등록서류 분리)와 일치, 모듈 경계 깔끔 |

### 범위 밖 (의도적 연기)
- HWPX 레이아웃 충실도 / 임의 서식 자동복제(Option 3) — 별도 스펙.
- 가격제안서·산출내역서(서식1-5/1-6) — 가격은 DB에 없고 담당자 입력 영역.
- 개인정보동의서·입찰참가신청서·사용인감계 — P8 후속 확장 후보(이번 범위 아님).
- 발주처 자동 파싱(공고→`client_org`) — 후속 문서파싱 작업. 이번엔 미제공 시 `[확인 필요]`.

## 3. 아키텍처

신규 모듈 **`src/bidding_agent/render/forms.py`**. 매칭·LLM과 무관한 순수 전사+템플릿이라 제안서 렌더러와 분리한다. 입력은 기존 `CompletionDraft`를 그대로 재사용(신규 데이터 모델 없음, P7 결합점 불변).

```
CompletionDraft (orchestrator가 이미 생성: company, agents, req)
   └─ render_registration_forms(draft, "out/입찰등록서류_초안.hwpx")
        ├─ _poa_section(company, _delegate(agents), req)      # 위임장
        └─ _pledge_section(company, req)                      # 청렴서약서
        → Document(sections=[Section(children=[...])]).save_to_path()   # LLM 없음
```

## 4. 컴포넌트

- **템플릿 상수** (`forms.py` 내):
  - `_POA_STATEMENT` — 위임 문구(상기인을 대리인으로 위임…), `{용역명}` 치환.
  - `_PLEDGE_CLAUSES` — 표준 청렴서약 5개 조항, `{발주처}`·`{용역명}` 치환. 표준 공공조달 문안 기반(공고 원문 복제 아님).
- **슬롯 빌더**:
  - `_pledge_section(company, req) -> list` — `Heading/Paragraph/Table` 리스트.
  - `_poa_section(company, agent, req) -> list`.
- **헬퍼**:
  - `_delegate(agents) -> Agent | None` — `can_delegate=True` 첫 인원.
  - `_slot(v) -> str` — 빈값이면 `[확인 필요]` (기존 렌더러의 `_CONFIRM` 규칙과 동일).
- **공개 함수**: `render_registration_forms(draft, out_path) -> str` — 두 섹션 조립→저장→경로 반환.
- **모델 변경(최소)**: `models.Requirements`에 `client_org: str = ""` 추가. 발주처는 용역명과 같은 공고 메타데이터. 기본값이 있어 기존 호출 불변, 파서가 후속에 채움.
- **엔트리**: `examples/run_sample1.py`에 `render_registration_forms` 호출 1줄 추가(E2E 시연).

## 5. 슬롯 매핑 & 데이터 갭

| 폼 | 슬롯 | 출처 | 갭 처리 |
|---|---|---|---|
| 위임장 | 대표자 성명/업체명/주소/연락처 | CompanyInfo | 채움 |
| | 대표자 생년월일 | DB 없음 | `[확인 필요]` |
| | 대리인 성명/생년월일/연락처 | Agent(DB6) | 채움 |
| | 대리인 주소 | DB 없음 | `[확인 필요]` |
| | (대리인 미지정) | — | 전 칸 `[확인 필요]` + 안내줄 |
| | 용역명 | req.task_name | 채움 |
| 청렴서약서 | 상호/주소/대표자/사업자번호 | CompanyInfo | 채움 |
| 공통 | 발주처 | req.client_org | 없으면 `[확인 필요]` |
| 공통 | 날짜·서명·날인 | — | **의도적 공란**(수기), `[확인 필요]` 아님 |

**핵심 구분:** *데이터 갭 → `[확인 필요]`* vs *서명/날인/작성일 → 공란*(원본 서식도 공란, 담당자 수기 확정).
각 폼 상단에 디스클레이머: `※ 표준 문안 기반 검토용 초안 — 발주기관 지정 서식·문안 대조 필요`.

## 6. 에러 처리

- DB에 없는 값은 생성 금지(하드 제약) → `[확인 필요]`.
- 대리인 미지정 시 위임장은 스킵하지 않고 골격+`[확인 필요]`로 렌더(HITL이 보도록).
- HWPX 저장 실패는 예외 그대로 전파(조용한 실패 없음).

## 7. 테스트 (TDD)

`tests/test_forms.py` — Fake 데이터, 네트워크/키 불필요:

1. `test_pledge_fills_company_slots` — 회사명·대표자·사업자번호·용역명 반영.
2. `test_pledge_marks_missing_as_confirm` — 빈 CompanyInfo → `[확인 필요]`.
3. `test_poa_fills_delegate` — Agent(can_delegate) → 대리인 성명/생년월일 채움.
4. `test_poa_no_delegate_marks_confirm` — 대리인 없음 → `[확인 필요]`+안내.
5. `test_client_org_missing_is_confirm` — req.client_org 없음 → 발주처 `[확인 필요]`.
6. `test_signature_date_is_blank_not_confirm` — 작성일/서명란은 공란(≠`[확인 필요]`).
7. `test_render_writes_valid_hwpx` — 파일 생성 + python-hwpx로 재오픈 성공.

검증 방식: 슬롯 빌더 반환 객체의 텍스트를 직접 검사(파일 IO 없이 결정적). 빌더 API가 텍스트를 노출하지 않으면 임시 HWPX 렌더→재추출로 대체(구현 시 `hwpx.builder` API 확인).

## 8. 영향 받는 파일

- 신규: `src/bidding_agent/render/forms.py`, `tests/test_forms.py`
- 수정: `src/bidding_agent/models.py`(Requirements에 `client_org` 추가), `examples/run_sample1.py`(호출 1줄)
- 불변: `hwpx_renderer.py`, `orchestrator.py`, `slots.py`, `draft.py`, 매칭/LLM 일체
