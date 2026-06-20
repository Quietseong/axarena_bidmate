# P8 서약·위임 boilerplate 폼 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 업로드 DB(회사정보·대리인) + 공고요건으로 위임장·청렴계약이행서약서 2종을 슬롯 치환해 `입찰등록서류` HWPX 검토용 초안을 생성한다.

**Architecture:** 매칭·LLM과 무관한 순수 전사+내장 템플릿. 신규 `render/forms.py`가 기존 `CompletionDraft`를 입력받아 hwpx.builder로 두 폼을 조립하고, 제안서 렌더러(`hwpx_renderer.py`)와 별개의 HWPX 파일로 저장한다. 본문은 표준 공공조달 문안 기반이며 발주처·용역명·회사정보 슬롯만 치환한다.

**Tech Stack:** Python 3.13, python-hwpx(`hwpx.builder`/`hwpx.document`), pytest. (ADR-0007/0008)

## Global Constraints

- DB·요건에 없는 값은 생성·추정 금지 → `[확인 필요]`로 표시. (시스템 프롬프트 하드제약)
- 서명·날인·작성일자는 **의도적 공란**(담당자 수기)이며 `[확인 필요]`로 취급하지 않는다.
- 각 폼 상단에 디스클레이머: `※ 표준 문안 기반 검토용 초안 — 발주기관 지정 서식·문안 대조 및 서명·날인은 담당자 확인 필요.`
- 출력 언어 한국어. 본문은 표준 문안 기반(공고 원문 복제 아님).
- 이 환경은 **git 저장소가 아님** — 각 태스크의 "커밋" 단계는 생략하고 테스트 green으로 완료 판정한다(필요 시 `git init` 후 진행).
- **실행 환경(중요):** 시스템 PATH의 `python`은 Microsoft Store 스텁(가짜)일 수 있다. 반드시 실파이썬을 사용한다:
  `%LOCALAPPDATA%\Programs\Python\Python313\python.exe` (확인됨: Python 3.13.14, python-hwpx/pytest/pypdf 설치).
  Windows 콘솔 cp949 인코딩 깨짐을 피하려면 한글 출력 전 `PYTHONUTF8=1`을 설정한다.
  PowerShell 예: `$env:PYTHONUTF8=1; & "$env:LOCALAPPDATA\Programs\Python\Python313\python.exe" -m pytest tests/test_forms.py -v`
  (계획의 `PYTHONUTF8=1 python ...` 표기는 이 실파이썬 호출로 치환할 것.)
- **한글 리터럴 주의:** 셸 명령에 한글을 직접 넣으면 인코딩 손실로 깨진다. 한글 경로·문자열은 Read/Write/Edit 도구나 UTF-8 파일 경유로 다루고, 파일시스템 경로는 NFC/NFD 불일치 가능성을 고려한다(필요 시 `glob`+`unicodedata.normalize("NFC", ...)` 매칭).

## File Structure

- **신규** `src/bidding_agent/render/forms.py` — 서약·위임 폼 템플릿 상수 + 슬롯 빌더 + 공개 렌더러. 단일 책임: 입찰등록서류 폼 렌더.
- **신규** `tests/test_forms.py` — 폼 단위/통합 테스트(Fake 데이터, 네트워크 불필요).
- **수정** `src/bidding_agent/models.py` — `Requirements`에 `client_org: str = ""` 추가(발주처 공고 메타데이터).
- **수정** `examples/run_sample1.py` — 렌더러 호출 1줄 추가(E2E 시연).
- **불변** `hwpx_renderer.py`, `orchestrator.py`, `slots.py`, `draft.py`, 매칭/LLM 일체.

참고 데이터 모델(기존, 변경 없음):
- `slots.CompanyInfo`: `.name`(회사명 국문), `.ceo`(대표자명), `.biz_reg_no`(사업자등록번호), `.address`(주소 도로명), `.phone`(대표 전화).
- `slots.Agent`: `kind, name, birth, dept, position, contact, can_delegate`(주소 필드 없음).
- `draft.CompletionDraft`: `.company`(CompanyInfo), `.agents`(list[Agent]), `.req`(Requirements).

---

### Task 1: `client_org` 필드 + 청렴계약이행서약서 섹션

**Files:**
- Modify: `src/bidding_agent/models.py` (`Requirements` 데이터클래스)
- Create: `src/bidding_agent/render/forms.py`
- Test: `tests/test_forms.py`

**Interfaces:**
- Consumes: `slots.CompanyInfo`, `models.Requirements`, `hwpx.builder.{Heading,Paragraph,Table}`
- Produces:
  - `Requirements.client_org: str`(기본 `""`) — 발주처명.
  - `forms._CONFIRM: str = "[확인 필요]"`, `forms._DISCLAIMER: str`, `forms._SIGN_DATE: str` — 모듈 상수.
  - `forms._slot(v) -> str` — 빈값(`None`/`""`)이면 `_CONFIRM`, 아니면 `str(v)`.
  - `forms._pledge_section(company: CompanyInfo, req: Requirements) -> list` — 청렴서약서 children(Heading/Paragraph/Table 리스트).

- [ ] **Step 1: 실패 테스트 작성** — `tests/test_forms.py`

```python
from bidding_agent.models import Requirements
from bidding_agent.slots import CompanyInfo
from bidding_agent.render.forms import _pledge_section, _SIGN_DATE

REQ = Requirements(task_name="테스트 용역", min_career_months=36,
                   similar_min_amount=25_000_000, similar_window_months=36,
                   client_org="테스트발주처")


def _company(**over) -> CompanyInfo:
    fields = {
        "회사명 (국문)": "㈜테스트",
        "대표자명": "홍길동",
        "사업자등록번호": "123-45-67890",
        "주소 (도로명)": "서울시 강남구 테헤란로 1",
        "대표 전화": "02-000-0000",
    }
    fields.update(over)
    return CompanyInfo(fields=fields)


def _all_text(children) -> str:
    """builder children(Heading/Paragraph/Table)의 모든 문자열을 모은다 — 파일 IO 없이 검사."""
    out = []
    for c in children:
        if hasattr(c, "text"):
            out.append(c.text)
        if hasattr(c, "header"):
            out.extend(str(h) for h in c.header)
        if hasattr(c, "rows"):
            for row in c.rows:
                out.extend(str(cell) for cell in row)
    return " | ".join(out)


def test_pledge_fills_company_slots():
    txt = _all_text(_pledge_section(_company(), REQ))
    for token in ("㈜테스트", "홍길동", "123-45-67890", "테스트 용역", "테스트발주처"):
        assert token in txt
    assert "[확인 필요]" not in txt


def test_pledge_marks_missing_as_confirm():
    txt = _all_text(_pledge_section(CompanyInfo(fields={}), REQ))
    assert "[확인 필요]" in txt


def test_client_org_missing_is_confirm():
    req = Requirements(task_name="t", min_career_months=36,
                       similar_min_amount=1, similar_window_months=36)  # client_org="" 기본
    txt = _all_text(_pledge_section(_company(), req))
    assert "[확인 필요]" in txt  # 발주처 자리


def test_signature_date_is_blank_not_confirm():
    txt = _all_text(_pledge_section(_company(), REQ))
    assert _SIGN_DATE in txt          # 작성일은 공란 placeholder
    assert "[확인 필요]" not in txt    # 데이터 완비 시 날짜를 갭으로 취급하지 않음
```

- [ ] **Step 2: 실패 확인**

Run: `PYTHONUTF8=1 python -m pytest tests/test_forms.py -v`
Expected: FAIL (ImportError: `_pledge_section` / `Requirements` has no `client_org`)

- [ ] **Step 3: 모델 필드 추가** — `src/bidding_agent/models.py`

`Requirements` 데이터클래스 끝에 필드 추가(기본값 있어 기존 호출 불변):

```python
@dataclass
class Requirements:
    task_name: str
    min_career_months: int
    similar_min_amount: int
    similar_window_months: int
    client_org: str = ""
```

- [ ] **Step 4: 청렴서약서 구현** — `src/bidding_agent/render/forms.py` (신규)

```python
"""입찰등록서류 서약·위임 폼 렌더러 (P8) — CompletionDraft → 위임장·청렴서약서 HWPX.

매칭·LLM과 무관한 순수 전사+내장 템플릿. 본문은 표준 공공조달 문안 기반이며 발주처·용역명·
회사정보 슬롯만 치환한다. 결과는 검토용 초안 — 발주기관 지정 서식·문안 대조 및 서명·날인은
담당자(HITL) 몫이다. DB에 없는 값은 [확인 필요](생성 금지)."""
from hwpx.builder import Document, Heading, Paragraph, Section, Table

from bidding_agent.draft import CompletionDraft
from bidding_agent.models import Requirements
from bidding_agent.slots import Agent, CompanyInfo

_CONFIRM = "[확인 필요]"
_DISCLAIMER = ("※ 표준 문안 기반 검토용 초안 — 발주기관 지정 서식·문안 대조 및 "
               "서명·날인은 담당자 확인 필요.")
_SIGN_DATE = "20      .      .      ."  # 작성일: 의도적 공란(담당자 수기)

_PLEDGE_CLAUSES = [
    "1. 입찰가격의 유지나 특정인의 낙찰을 위한 담합 등 입찰의 공정한 경쟁을 저해하는 "
    "일체의 불공정행위를 하지 않겠습니다.",
    "2. 입찰·계약체결 및 계약이행 과정에서 관계직원에게 직·간접적으로 금품·향응 등 "
    "부당한 이익을 제공하지 않겠습니다.",
    "3. 위 사항을 위반한 사실이 드러날 경우 낙찰자 결정 취소·계약 해지 등 발주기관의 "
    "조치를 감수하고 민·형사상 이의를 제기하지 않겠습니다.",
    "4. 임직원이 뇌물 제공·담합 등 불공정행위를 하지 않도록 회사윤리강령을 운영하고, "
    "내부 제보자에게 불이익을 주지 않겠습니다.",
    "5. 하도급 계약의 체결·이행에 있어 하도급자로부터 금품을 수수하거나 부당·불공정한 "
    "행위를 하지 않겠습니다.",
]


def _slot(v) -> str:
    return str(v) if v not in (None, "") else _CONFIRM


def _pledge_section(company: CompanyInfo, req: Requirements) -> list:
    org = _slot(req.client_org)
    title = _slot(req.task_name)
    children = [
        Heading(1, "청렴계약 이행 서약서"),
        Paragraph(_DISCLAIMER),
        Paragraph(
            f"당사는 청렴계약제 시행 취지에 적극 호응하여, {org}에서 발주하는 "
            f"「{title}」 입찰에 참여함에 있어 당사 및 하도급 업체의 임직원과 대리인은 "
            "다음을 서약합니다."),
    ]
    children += [Paragraph(c) for c in _PLEDGE_CLAUSES]
    children.append(Paragraph(_SIGN_DATE, align="right"))
    children.append(Table(
        header=["항목", "내용"],
        rows=[
            ["상호(법인명)", _slot(company.name)],
            ["주소", _slot(company.address)],
            ["대표자", _slot(company.ceo) + "        (인)"],
            ["사업자등록번호", _slot(company.biz_reg_no)],
        ],
        column_widths=[30, 70]))
    children.append(Paragraph(f"{org} 원장 귀하"))
    return children
```

- [ ] **Step 5: 통과 확인**

Run: `PYTHONUTF8=1 python -m pytest tests/test_forms.py -v`
Expected: PASS (4 passed)

- [ ] **Step 6: 커밋** (git 저장소일 때만; 아니면 생략)

```bash
git add src/bidding_agent/models.py src/bidding_agent/render/forms.py tests/test_forms.py
git commit -m "feat: 청렴서약서 슬롯 렌더 + Requirements.client_org"
```

---

### Task 2: 위임장 섹션

**Files:**
- Modify: `src/bidding_agent/render/forms.py`
- Test: `tests/test_forms.py` (테스트 추가)

**Interfaces:**
- Consumes: `slots.Agent`, `slots.CompanyInfo`, `models.Requirements`, Task 1의 `_slot`/`_CONFIRM`/`_DISCLAIMER`/`_SIGN_DATE`
- Produces:
  - `forms._delegate(agents) -> Agent | None` — `can_delegate=True`인 첫 인원, 없으면 `None`.
  - `forms._poa_section(company: CompanyInfo, agent: Agent | None, req: Requirements) -> list` — 위임장 children. 대표자 생년월일·대리인 주소는 DB 미보유라 항상 `_CONFIRM`. `agent`가 `None`이면 대리인 전 칸 `_CONFIRM` + 안내줄.

- [ ] **Step 1: 실패 테스트 작성** — `tests/test_forms.py` 에 추가

파일 상단 import 줄을 다음으로 교체(기존 `_pledge_section, _SIGN_DATE`에 추가):

```python
from bidding_agent.render.forms import (
    _delegate, _poa_section, _pledge_section, _SIGN_DATE,
)
from bidding_agent.slots import Agent, CompanyInfo
```

테스트 함수 추가:

```python
def _agent(can=True) -> Agent:
    return Agent(kind="대리인", name="김대리", birth="1990-01-01", dept="총무",
                 position="과장", contact="010-1111-2222", can_delegate=can)


def test_delegate_picks_first_can_delegate():
    a1 = _agent(can=False)
    a2 = _agent(can=True)
    assert _delegate([a1, a2]) is a2
    assert _delegate([_agent(can=False)]) is None
    assert _delegate([]) is None


def test_poa_fills_delegate():
    txt = _all_text(_poa_section(_company(), _agent(), REQ))
    for token in ("김대리", "1990-01-01", "테스트 용역", "㈜테스트"):
        assert token in txt


def test_poa_no_delegate_marks_confirm():
    txt = _all_text(_poa_section(_company(), None, REQ))
    assert "[확인 필요]" in txt
    assert "대리인이 지정되지 않" in txt
```

- [ ] **Step 2: 실패 확인**

Run: `PYTHONUTF8=1 python -m pytest tests/test_forms.py -v`
Expected: FAIL (ImportError: `_delegate` / `_poa_section`)

- [ ] **Step 3: 위임장 구현** — `src/bidding_agent/render/forms.py` 에 추가

Task 1 코드 아래에 추가:

```python
_POA_STATEMENT = ("「{title}」 입찰 참가에 있어 상기인을 업체의 대표자 또는 "
                  "입찰참가자의 대리인으로 위임하였음을 증명합니다.")


def _delegate(agents) -> "Agent | None":
    return next((a for a in agents if a.can_delegate), None)


def _poa_section(company: CompanyInfo, agent: "Agent | None", req: Requirements) -> list:
    org = _slot(req.client_org)
    title = _slot(req.task_name)
    rep_rows = [
        ["성명", _slot(company.ceo)],
        ["생년월일", _CONFIRM],          # DB 미보유
        ["주소", _slot(company.address)],
        ["업체명", _slot(company.name)],
        ["연락처", _slot(company.phone)],
    ]
    children = [Heading(1, "위임장"), Paragraph(_DISCLAIMER),
                Table(header=["대표자", ""], rows=rep_rows, column_widths=[30, 70])]
    if agent is None:
        agent_rows = [[k, _CONFIRM] for k in ("성명", "생년월일", "주소", "업체명", "연락처")]
    else:
        agent_rows = [
            ["성명", _slot(agent.name)],
            ["생년월일", _slot(agent.birth)],
            ["주소", _CONFIRM],          # Agent에 주소 필드 없음
            ["업체명", _slot(company.name)],
            ["연락처", _slot(agent.contact)],
        ]
    children.append(Table(header=["대리인", ""], rows=agent_rows, column_widths=[30, 70]))
    children.append(Paragraph(_POA_STATEMENT.format(title=title)))
    if agent is None:
        children.append(Paragraph(
            "※ DB6_대리인에 위임 가능한 대리인이 지정되지 않았습니다 — 담당자 지정 필요."))
    children += [
        Paragraph(_SIGN_DATE, align="right"),
        Paragraph("대표자 :              (인)        대리인 :              (인)", align="right"),
        Paragraph(f"{org} 원장 귀하"),
    ]
    return children
```

- [ ] **Step 4: 통과 확인**

Run: `PYTHONUTF8=1 python -m pytest tests/test_forms.py -v`
Expected: PASS (7 passed)

- [ ] **Step 5: 커밋** (git 저장소일 때만; 아니면 생략)

```bash
git add src/bidding_agent/render/forms.py tests/test_forms.py
git commit -m "feat: 위임장 슬롯 렌더 + 대리인 선택/미지정 처리"
```

---

### Task 3: 공개 렌더러 + 엔트리 통합

**Files:**
- Modify: `src/bidding_agent/render/forms.py`
- Modify: `examples/run_sample1.py`
- Test: `tests/test_forms.py` (테스트 추가)

**Interfaces:**
- Consumes: `draft.CompletionDraft`, Task 1·2의 `_pledge_section`/`_poa_section`/`_delegate`, `hwpx.builder.{Document,Section}`
- Produces:
  - `forms.render_registration_forms(draft: CompletionDraft, out_path: str) -> str` — 위임장+청렴서약서를 한 HWPX로 저장하고 `out_path` 반환.

- [ ] **Step 1: 실패 테스트 작성** — `tests/test_forms.py` 에 추가

파일 상단에 import 추가:

```python
from hwpx.document import HwpxDocument

from bidding_agent.db.loader import find_db_path
from bidding_agent.llm.adapter import FakeLLMAdapter
from bidding_agent.orchestrator import build_completion_draft
from bidding_agent.render.forms import render_registration_forms
from tests.fixtures.sample1_requirements import SAMPLE1_REQ
```

테스트 함수 추가:

```python
def test_render_registration_forms_writes_valid_hwpx(tmp_path):
    fake = FakeLLMAdapter([[], []])  # 폼은 매칭 결과를 쓰지 않음 — 빈 선택으로 충분
    draft = build_completion_draft(find_db_path("."), SAMPLE1_REQ, fake)
    out = tmp_path / "입찰등록서류_초안.hwpx"
    result = render_registration_forms(draft, str(out))
    assert result == str(out)
    assert out.exists() and out.stat().st_size > 0
    text = HwpxDocument.open(str(out)).export_text()  # 재오픈 가능(유효 HWPX)
    for token in ("청렴계약", "위임장", "검토용 초안", "㈜인트윈"):
        assert token in text
```

- [ ] **Step 2: 실패 확인**

Run: `PYTHONUTF8=1 python -m pytest tests/test_forms.py::test_render_registration_forms_writes_valid_hwpx -v`
Expected: FAIL (ImportError: `render_registration_forms`)

- [ ] **Step 3: 공개 렌더러 구현** — `src/bidding_agent/render/forms.py` 에 추가

```python
def render_registration_forms(draft: CompletionDraft, out_path: str) -> str:
    """위임장 + 청렴서약서를 입찰등록서류 HWPX로 저장하고 경로 반환. (HITL 검토용 초안)"""
    children = [Heading(1, f"입찰등록서류 (검토용 초안) — {_slot(draft.req.task_name)}")]
    children += _poa_section(draft.company, _delegate(draft.agents), draft.req)
    children += _pledge_section(draft.company, draft.req)
    Document(sections=[Section(children=children)]).save_to_path(out_path)
    return out_path
```

- [ ] **Step 4: 통과 확인**

Run: `PYTHONUTF8=1 python -m pytest tests/test_forms.py -v`
Expected: PASS (8 passed)

- [ ] **Step 5: 엔트리 통합** — `examples/run_sample1.py`

import 블록에 추가:

```python
from bidding_agent.render.forms import render_registration_forms
```

`main()`에서 `render_hwpx(draft, out)` 호출 직후에 추가:

```python
    reg = os.path.join("out", "입찰등록서류_초안_샘플1.hwpx")
    render_registration_forms(draft, reg)
    print(f">> 입찰등록서류 생성 완료: {reg}")
```

- [ ] **Step 5b: 엔트리 스모크 실행**

Run: `PYTHONUTF8=1 python examples/run_sample1.py`
Expected: 콘솔에 `>> 입찰등록서류 생성 완료: out\입찰등록서류_초안_샘플1.hwpx` 출력 + 파일 생성.

- [ ] **Step 6: 전체 테스트 + 커밋** (git 저장소일 때만; 아니면 전체 테스트만)

```bash
PYTHONUTF8=1 python -m pytest -v
git add src/bidding_agent/render/forms.py examples/run_sample1.py tests/test_forms.py
git commit -m "feat: 입찰등록서류 렌더러(위임장+청렴서약서) + 엔트리 통합"
```

Expected: 기존 32 + 신규 8 = 40 passed (EVAL skip 1).

---

## Self-Review

**1. Spec coverage:**
- 스펙 D2(위임장+청렴서약서) → Task 1(서약)·Task 2(위임). ✔
- D3(내장 템플릿+슬롯 치환) → `_PLEDGE_CLAUSES`/`_POA_STATEMENT` 상수 + `_slot`. ✔
- D4(별도 파일) → `render_registration_forms` 독립 HWPX + 엔트리 `입찰등록서류_초안_샘플1.hwpx`. ✔
- 슬롯 매핑(§5): 회사정보 4슬롯·대리인·용역명·발주처·DB갭(생년월일·대리인주소)·날짜공란 → Task 1·2 코드/테스트로 전부 커버. ✔
- 에러처리(§6): DB갭→`[확인 필요]`(test 2/3/5), 대리인 미지정 골격+안내(test poa_no_delegate), 저장실패 예외전파(예외 미포획). ✔
- 테스트(§7) 7개 → 본 계획 8개(`_delegate` 단위테스트 1개 추가)로 충족. ✔
- 모델 변경(`client_org`) → Task 1 Step 3. ✔

**2. Placeholder scan:** 모든 Step에 실제 코드/명령 포함. "적절히 처리" 류 없음. ✔

**3. Type consistency:** `_slot`/`_CONFIRM`/`_DISCLAIMER`/`_SIGN_DATE`(Task1) ↔ Task2·3에서 동일 사용. `_pledge_section(company,req)`·`_poa_section(company,agent,req)`·`_delegate(agents)`·`render_registration_forms(draft,out)` 시그니처가 Interfaces↔테스트↔호출부에서 일치. `CompanyInfo.name/ceo/biz_reg_no/address/phone`, `Agent.name/birth/contact/can_delegate`, `Requirements.client_org/task_name` 모두 실제 슬롯 정의와 일치. ✔
