# 입찰 에이전트 — 매칭 코어 PoC Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 인트윈 DB와 샘플1 공고 요건을 입력받아 적합한 수행실적 8건·참여인력 7명·PM 후보를 근거와 함께 선택하는 매칭 코어를 만든다 (HWPX·웹앱·문서파싱 제외).

**Architecture:** 규칙 필터(정량 조건) + LLM 근거(순위·서술) 하이브리드 매처. 문서 파싱은 이 플랜 밖이므로 공고 요건은 `Requirements` 픽스처로 주입한다. LLM은 어댑터 인터페이스 뒤에 두고 테스트는 Fake 어댑터로 결정적으로 검증한다.

**Tech Stack:** Python 3.11+, openpyxl(xlsx), anthropic(Claude API), pytest. (ADR-0001/0003/0004)

## Global Constraints

- DB에 없는 정보는 생성·추정 금지. 근거 없는 값은 빈 채로 두고 `[확인 필요]` 표시. (PRD §4)
- 모든 추천에 공고 요건과 매칭한 근거를 1~2줄 부착. (PRD §5)
- PM은 자동 확정 금지 — `is_pm_candidate=True` 후보로만 표시. (ADR-0005)
- 출력 한국어. 금액 단위 원, 기간 YYYY-MM.
- DB 파일 경로: 루트의 유일한 `*.xlsx`. 시트 `DB3_인력`(헤더 2행, 데이터 3행~, 19컬럼), `DB4_수주실적`(헤더 2행, 데이터 3행~, 16컬럼).
- LLM 모델: 매칭 근거는 `claude-sonnet-4-6` 기본. (ADR-0004)

---

### Task 1: 프로젝트 스캐폴드

**Files:**
- Create: `pyproject.toml`
- Create: `src/bidding_agent/__init__.py`
- Create: `tests/__init__.py`
- Create: `tests/test_smoke.py`

**Interfaces:**
- Produces: 설치 가능한 `bidding_agent` 패키지, `pytest` 실행 환경.

- [ ] **Step 1: 실패 테스트 작성** — `tests/test_smoke.py`

```python
def test_package_imports():
    import bidding_agent
    assert bidding_agent.__version__ == "0.1.0"
```

- [ ] **Step 2: 실패 확인**

Run: `python -m pytest tests/test_smoke.py -v`
Expected: FAIL (ModuleNotFoundError: bidding_agent)

- [ ] **Step 3: 최소 구현**

`pyproject.toml`:
```toml
[project]
name = "bidding-agent"
version = "0.1.0"
requires-python = ">=3.11"
dependencies = ["openpyxl>=3.1", "anthropic>=0.40"]

[project.optional-dependencies]
dev = ["pytest>=8.0"]

[tool.pytest.ini_options]
pythonpath = ["src"]
testpaths = ["tests"]
```

`src/bidding_agent/__init__.py`:
```python
__version__ = "0.1.0"
```

`tests/__init__.py`: (빈 파일)

- [ ] **Step 4: 통과 확인**

Run: `pip install -e ".[dev]" && python -m pytest tests/test_smoke.py -v`
Expected: PASS

- [ ] **Step 5: 커밋**

```bash
git add pyproject.toml src/bidding_agent/__init__.py tests/__init__.py tests/test_smoke.py
git commit -m "chore: scaffold bidding_agent package"
```

---

### Task 2: 도메인 모델

**Files:**
- Create: `src/bidding_agent/models.py`
- Test: `tests/test_models.py`

**Interfaces:**
- Produces:
  - `PersonnelRecord(person_id:str, name:str, position:str, dept:str, career_total_months:int, duty:str, certs:str, edu_degree:str)` — DB3 핵심 필드 (전체 19컬럼 중 매칭에 쓰는 부분만 우선; 나머지는 `raw:dict`에 보존)
  - `PerformanceRecord(task_name:str, client:str, start:str, end:str, amount:int, category:str, keywords:str)` — DB4 핵심 필드, 나머지 `raw:dict`
  - `Requirements(task_name:str, min_career_months:int, similar_min_amount:int, similar_window_months:int)` — 공고 정량 요건
  - `Recommendation(kind:str, ref:str, rationale:str, is_pm_candidate:bool=False)` — kind in {"performance","personnel"}

- [ ] **Step 1: 실패 테스트 작성** — `tests/test_models.py`

```python
from bidding_agent.models import (
    PersonnelRecord, PerformanceRecord, Requirements, Recommendation,
)


def test_personnel_record_holds_core_fields_and_raw():
    p = PersonnelRecord(
        person_id="P001", name="허지수", position="팀장", dept="사업총괄",
        career_total_months=47, duty="총괄", certs="", edu_degree="석사",
        raw={"비고": "x"},
    )
    assert p.name == "허지수"
    assert p.career_total_months == 47
    assert p.raw["비고"] == "x"


def test_requirements_defaults_for_sample1():
    r = Requirements(
        task_name="2026 경북 글로벌 미래모빌리티 포럼 기획 및 운영 용역",
        min_career_months=36, similar_min_amount=25_000_000, similar_window_months=36,
    )
    assert r.min_career_months == 36
    assert r.similar_min_amount == 25_000_000


def test_recommendation_pm_flag_defaults_false():
    rec = Recommendation(kind="personnel", ref="허지수", rationale="총괄 적합")
    assert rec.is_pm_candidate is False
```

- [ ] **Step 2: 실패 확인**

Run: `python -m pytest tests/test_models.py -v`
Expected: FAIL (ImportError)

- [ ] **Step 3: 최소 구현** — `src/bidding_agent/models.py`

```python
from dataclasses import dataclass, field


@dataclass
class PersonnelRecord:
    person_id: str
    name: str
    position: str
    dept: str
    career_total_months: int
    duty: str
    certs: str
    edu_degree: str
    raw: dict = field(default_factory=dict)


@dataclass
class PerformanceRecord:
    task_name: str
    client: str
    start: str
    end: str
    amount: int
    category: str
    keywords: str
    raw: dict = field(default_factory=dict)


@dataclass
class Requirements:
    task_name: str
    min_career_months: int
    similar_min_amount: int
    similar_window_months: int


@dataclass
class Recommendation:
    kind: str
    ref: str
    rationale: str
    is_pm_candidate: bool = False
```

- [ ] **Step 4: 통과 확인**

Run: `python -m pytest tests/test_models.py -v`
Expected: PASS (3 passed)

- [ ] **Step 5: 커밋**

```bash
git add src/bidding_agent/models.py tests/test_models.py
git commit -m "feat: add domain models for matching core"
```

---

### Task 3: DB 로더 (openpyxl)

**Files:**
- Create: `src/bidding_agent/db/__init__.py`
- Create: `src/bidding_agent/db/loader.py`
- Test: `tests/test_db_loader.py`

**Interfaces:**
- Consumes: `PersonnelRecord`, `PerformanceRecord` (Task 2)
- Produces:
  - `find_db_path(root:str) -> str` — root에서 유일한 `*.xlsx` 경로 반환 (없거나 2개↑면 ValueError)
  - `load_personnel(path:str) -> list[PersonnelRecord]` — `DB3_인력` 시트, 헤더 2행, 데이터 3행~. 빈 행(성명 공란) 스킵. `career_total_months`는 "경력 총합" 셀(예: "3년 11개월")을 개월수로 파싱; 파싱 불가 시 0.
  - `load_performance(path:str) -> list[PerformanceRecord]` — `DB4_수주실적` 시트. `amount`는 "계약금액" 숫자화; 기간은 "수행기간(시작/종료)" 문자열.
  - `parse_career_to_months(text:str) -> int` — "N년 M개월"→개월. 보조 함수.

- [ ] **Step 1: 실패 테스트 작성** — `tests/test_db_loader.py`

```python
import pytest
from bidding_agent.db.loader import (
    find_db_path, load_personnel, load_performance, parse_career_to_months,
)

ROOT = "."


def test_parse_career_to_months():
    assert parse_career_to_months("3년 11개월") == 47
    assert parse_career_to_months("5년 0개월") == 60
    assert parse_career_to_months("") == 0


def test_find_db_path_returns_single_xlsx():
    path = find_db_path(ROOT)
    assert path.endswith(".xlsx")


def test_load_personnel_contains_known_people():
    people = load_personnel(find_db_path(ROOT))
    names = {p.name for p in people}
    # 샘플1 완성본에 등장하는 인력은 DB에 존재해야 한다 (동일 회사)
    assert {"허지수", "박소영", "권은서", "김준혁", "이현아", "김정민", "조병혁"} <= names
    heo = next(p for p in people if p.name == "허지수")
    assert heo.career_total_months > 0


def test_load_performance_contains_known_projects():
    perfs = load_performance(find_db_path(ROOT))
    names = " | ".join(p.task_name for p in perfs)
    assert "메타버스" in names  # 메타버스·AI 콘텐츠 페스티벌 등 존재
    assert all(p.amount >= 0 for p in perfs)
```

- [ ] **Step 2: 실패 확인**

Run: `python -m pytest tests/test_db_loader.py -v`
Expected: FAIL (ImportError)

- [ ] **Step 3: 최소 구현** — `src/bidding_agent/db/loader.py`

```python
import glob
import os
import re

from openpyxl import load_workbook

from bidding_agent.models import PersonnelRecord, PerformanceRecord


def find_db_path(root: str) -> str:
    matches = glob.glob(os.path.join(root, "*.xlsx"))
    if len(matches) != 1:
        raise ValueError(f"expected exactly one .xlsx in {root}, found {len(matches)}")
    return matches[0]


def parse_career_to_months(text: str) -> int:
    if not text:
        return 0
    years = re.search(r"(\d+)\s*년", str(text))
    months = re.search(r"(\d+)\s*개월", str(text))
    return (int(years.group(1)) * 12 if years else 0) + (int(months.group(1)) if months else 0)


def _to_int(value) -> int:
    if value is None:
        return 0
    digits = re.sub(r"[^\d]", "", str(value))
    return int(digits) if digits else 0


def _norm(text) -> str:
    return re.sub(r"\s+", "", str(text or ""))  # 헤더 줄바꿈/공백 제거


def _load_sheet(path: str, sheet: str) -> tuple[dict, list]:
    wb = load_workbook(path, read_only=True, data_only=True)
    ws = wb[sheet]
    rows = list(ws.iter_rows(min_row=2, values_only=True))  # 2행=헤더, 3행~=데이터
    wb.close()
    header = {_norm(v): i for i, v in enumerate(rows[0]) if v}
    return header, rows[1:]


def _col(header: dict, *aliases: str) -> int:
    for a in aliases:
        na = _norm(a)
        for key, idx in header.items():
            if na in key:
                return idx
    raise KeyError(f"none of {aliases} in header {list(header)}")


def load_personnel(path: str) -> list[PersonnelRecord]:
    header, rows = _load_sheet(path, "DB3_인력")
    # 헤더명으로 매핑(위치 비의존). 주의: '경력 총합'은 완성본의 '해당분야근무경력'과
    # 의미가 다를 수 있음 — 매칭 정확도 검토 시 이 차이를 우선 확인할 것.
    ci = {k: _col(header, *v) for k, v in {
        "id": ("인력ID",), "name": ("성명",), "pos": ("직위", "직책"),
        "dept": ("소속", "부서"), "career": ("경력총합", "경력"),
        "duty": ("담당업무",), "cert": ("보유자격증", "자격증"), "edu": ("학위",),
    }.items()}
    out: list[PersonnelRecord] = []
    for r in rows:
        name = str(r[ci["name"]]).strip() if r[ci["name"]] else ""
        if not name:
            continue
        out.append(PersonnelRecord(
            person_id=str(r[ci["id"]] or ""), name=name,
            position=str(r[ci["pos"]] or ""), dept=str(r[ci["dept"]] or ""),
            career_total_months=parse_career_to_months(r[ci["career"]]),
            duty=str(r[ci["duty"]] or ""), certs=str(r[ci["cert"]] or ""),
            edu_degree=str(r[ci["edu"]] or ""), raw={"row": r},
        ))
    return out


def load_performance(path: str) -> list[PerformanceRecord]:
    header, rows = _load_sheet(path, "DB4_수주실적")
    ci = {k: _col(header, *v) for k, v in {
        "task": ("과업명",), "client": ("발주처기관명", "발주처"),
        "start": ("수행기간(시작)", "시작"), "end": ("수행기간(종료)", "종료"),
        "amount": ("계약금액",), "cat": ("정책카테고리", "카테고리"),
        "kw": ("핵심키워드", "키워드"),
    }.items()}
    out: list[PerformanceRecord] = []
    for r in rows:
        task = str(r[ci["task"]]).strip() if r[ci["task"]] else ""
        if not task:
            continue
        out.append(PerformanceRecord(
            task_name=task, client=str(r[ci["client"]] or ""),
            start=str(r[ci["start"]] or ""), end=str(r[ci["end"]] or ""),
            amount=_to_int(r[ci["amount"]]), category=str(r[ci["cat"]] or ""),
            keywords=str(r[ci["kw"]] or ""), raw={"row": r},
        ))
    return out
```

> 헤더명 매핑(P2 반영): 위치 인덱스 대신 헤더 텍스트로 컬럼을 찾아 셀 위치 변동에 견고. `_col`은 부분일치이므로 `경력총합`을 `경력`보다 먼저 시도. 매칭 정확도 점검 시 `경력 총합` vs `해당분야근무경력` 의미 차이를 최우선 확인.

- [ ] **Step 4: 통과 확인**

Run: `python -m pytest tests/test_db_loader.py -v`
Expected: PASS. 실패 시 헤더 인덱스 보정(위 참고) 후 재실행.

- [ ] **Step 5: 커밋**

```bash
git add src/bidding_agent/db/ tests/test_db_loader.py
git commit -m "feat: load 인력/수주실적 from xlsx into records"
```

---

### Task 4: 규칙 필터

**Files:**
- Create: `src/bidding_agent/matcher/__init__.py`
- Create: `src/bidding_agent/matcher/rules.py`
- Test: `tests/test_rules.py`

**Interfaces:**
- Consumes: `PersonnelRecord`, `PerformanceRecord`, `Requirements` (Task 2)
- Produces:
  - `filter_personnel(people:list[PersonnelRecord], req:Requirements) -> list[PersonnelRecord]` — `career_total_months >= req.min_career_months`
  - `filter_performance(perfs:list[PerformanceRecord], req:Requirements) -> list[PerformanceRecord]` — `amount >= req.similar_min_amount` (기간 윈도우는 추후; PoC는 금액 기준)

- [ ] **Step 1: 실패 테스트 작성** — `tests/test_rules.py`

```python
from bidding_agent.models import PersonnelRecord, PerformanceRecord, Requirements
from bidding_agent.matcher.rules import filter_personnel, filter_performance

REQ = Requirements(task_name="t", min_career_months=36,
                   similar_min_amount=25_000_000, similar_window_months=36)


def _p(name, months):
    return PersonnelRecord(name=name, person_id="", position="", dept="",
                           career_total_months=months, duty="", certs="", edu_degree="")


def _f(name, amount):
    return PerformanceRecord(task_name=name, client="", start="", end="",
                             amount=amount, category="", keywords="")


def test_filter_personnel_keeps_career_ge_threshold():
    people = [_p("권은서", 60), _p("박소영", 35)]
    kept = {p.name for p in filter_personnel(people, REQ)}
    assert kept == {"권은서"}  # 박소영 2년11개월(35) < 36 탈락


def test_filter_performance_keeps_amount_ge_threshold():
    perfs = [_f("큰행사", 122_300_000), _f("소액", 1_000_000)]
    kept = {p.task_name for p in filter_performance(perfs, REQ)}
    assert kept == {"큰행사"}
```

- [ ] **Step 2: 실패 확인**

Run: `python -m pytest tests/test_rules.py -v`
Expected: FAIL (ImportError)

- [ ] **Step 3: 최소 구현** — `src/bidding_agent/matcher/rules.py`

```python
from bidding_agent.models import PersonnelRecord, PerformanceRecord, Requirements


def filter_personnel(people: list[PersonnelRecord], req: Requirements) -> list[PersonnelRecord]:
    return [p for p in people if p.career_total_months >= req.min_career_months]


def filter_performance(perfs: list[PerformanceRecord], req: Requirements) -> list[PerformanceRecord]:
    return [p for p in perfs if p.amount >= req.similar_min_amount]
```

`src/bidding_agent/matcher/__init__.py`: (빈 파일)

- [ ] **Step 4: 통과 확인**

Run: `python -m pytest tests/test_rules.py -v`
Expected: PASS (2 passed)

- [ ] **Step 5: 커밋**

```bash
git add src/bidding_agent/matcher/ tests/test_rules.py
git commit -m "feat: rule filters for personnel/performance"
```

---

### Task 5: LLM 어댑터 (인터페이스 + Claude + Fake)

**Files:**
- Create: `src/bidding_agent/llm/__init__.py`
- Create: `src/bidding_agent/llm/adapter.py`
- Test: `tests/test_llm_adapter.py`

**Interfaces:**
- Produces:
  - `LLMAdapter` (Protocol): `rank_with_rationale(prompt:str) -> list[dict]` — 각 dict `{"ref":str, "rationale":str}`
  - `FakeLLMAdapter(responses:list[list[dict]])` — 테스트용, 호출마다 큐에서 다음 응답 반환(소진 시 `[]`). 하이브리드의 LLM 절반을 결정적으로 검증.
  - `ClaudeAdapter(model:str="claude-sonnet-4-6", client=None)` — anthropic 클라이언트로 호출, JSON 배열 응답 파싱. (네트워크 테스트 제외)

- [ ] **Step 1: 실패 테스트 작성** — `tests/test_llm_adapter.py`

```python
from bidding_agent.llm.adapter import FakeLLMAdapter, LLMAdapter


def test_fake_adapter_returns_queued_responses_in_order():
    fake = FakeLLMAdapter([
        [{"ref": "허지수", "rationale": "총괄 적합"}],
        [{"ref": "메타버스·AI 콘텐츠 페스티벌", "rationale": "유사 행사"}],
    ])
    assert fake.rank_with_rationale("p1") == [{"ref": "허지수", "rationale": "총괄 적합"}]
    assert fake.rank_with_rationale("p2")[0]["ref"].startswith("메타버스")
    assert fake.rank_with_rationale("p3") == []  # 큐 소진 후 빈 응답


def test_fake_adapter_satisfies_protocol():
    fake = FakeLLMAdapter([])
    assert isinstance(fake, LLMAdapter)
```

- [ ] **Step 2: 실패 확인**

Run: `python -m pytest tests/test_llm_adapter.py -v`
Expected: FAIL (ImportError)

- [ ] **Step 3: 최소 구현** — `src/bidding_agent/llm/adapter.py`

```python
import json
from typing import Protocol, runtime_checkable


@runtime_checkable
class LLMAdapter(Protocol):
    def rank_with_rationale(self, prompt: str) -> list[dict]:
        ...


class FakeLLMAdapter:
    def __init__(self, responses: list[list[dict]]):
        self._queue = list(responses)  # 호출마다 다음 응답 (인력→실적 순)

    def rank_with_rationale(self, prompt: str) -> list[dict]:
        return self._queue.pop(0) if self._queue else []


class ClaudeAdapter:
    def __init__(self, model: str = "claude-sonnet-4-6", client=None):
        self._model = model
        if client is None:
            import anthropic
            client = anthropic.Anthropic()
        self._client = client

    def rank_with_rationale(self, prompt: str) -> list[dict]:
        msg = self._client.messages.create(
            model=self._model,
            max_tokens=2000,
            messages=[{"role": "user", "content": prompt}],
        )
        text = msg.content[0].text
        return json.loads(text)
```

`src/bidding_agent/llm/__init__.py`: (빈 파일)

- [ ] **Step 4: 통과 확인**

Run: `python -m pytest tests/test_llm_adapter.py -v`
Expected: PASS (2 passed)

- [ ] **Step 5: 커밋**

```bash
git add src/bidding_agent/llm/ tests/test_llm_adapter.py
git commit -m "feat: LLM adapter protocol with Fake and Claude impls"
```

---

### Task 6: 매처 (규칙필터 + LLM 근거) — 샘플1 통합 검증

**Files:**
- Create: `src/bidding_agent/matcher/recommend.py`
- Create: `tests/fixtures/sample1_requirements.py`
- Test: `tests/test_matcher_sample1.py`

**Interfaces:**
- Consumes: `filter_personnel`/`filter_performance` (Task 4), `LLMAdapter` (Task 5), `load_personnel`/`load_performance` (Task 3), `Requirements`/`Recommendation` (Task 2)
- Produces:
  - `recommend(people, perfs, req, llm:LLMAdapter) -> dict` with keys `"performance":list[Recommendation]`, `"personnel":list[Recommendation]`. **선택(부분집합)**: LLM이 고른 항목 ∩ 규칙필터 통과분만 반환(전체 주석 아님). 인력은 전체 후보, 실적은 금액 규칙 통과분만 후보. PM 후보는 `is_pm_candidate=True`. 호출 순서 인력→실적 고정.
  - `build_personnel_prompt(candidates, req) -> str`, `build_performance_prompt(candidates, req) -> str`

- [ ] **Step 1: 실패 테스트 작성** — `tests/fixtures/sample1_requirements.py`

```python
from bidding_agent.models import Requirements

# docs/fixtures-sample1.md 기준 (제안요청서 정량 평가기준)
SAMPLE1_REQ = Requirements(
    task_name="2026 경북 글로벌 미래모빌리티 포럼 기획 및 운영 용역",
    min_career_months=36,
    similar_min_amount=25_000_000,
    similar_window_months=36,
)

SAMPLE1_EXPECTED_PERSONNEL = {
    "허지수", "박소영", "권은서", "김준혁", "이현아", "김정민", "조병혁",
}
SAMPLE1_EXPECTED_PM = "허지수"

# 주의: 아래 사업명은 완성본 표기 기준. DB4_수주실적의 실제 과업명 표기가
# 다르면(축약 등) 실제 DB 값으로 맞춰야 통합 테스트가 통과한다.
SAMPLE1_EXPECTED_PERFORMANCE = {
    "2025년 미래 건강전략 포럼 행사 및 건강도시 캠페인 운영",
    "2025년 WSCE 아산시 강소형 스마트시티 전시관 기획 조성 운영 용역",
    "2024년 미래 건강전략 포럼 행사 및 건강도시 캠페인 운영",
    "2024 하나금융 JOB 매칭 페스타 운영",
    "2024년 정보교육 행사통합 운영 용역",
    "메타버스·AI 콘텐츠 페스티벌 행사 대행",
    "메타버스 랩 성과발표회 운영 용역",
    "(재공고)2023년 창업진흥원 ESG 경영 주간행사 용역",
}
```

`tests/test_matcher_sample1.py`:

```python
from bidding_agent.db.loader import find_db_path, load_personnel, load_performance
from bidding_agent.llm.adapter import FakeLLMAdapter
from bidding_agent.matcher.recommend import recommend
from tests.fixtures.sample1_requirements import (
    SAMPLE1_REQ, SAMPLE1_EXPECTED_PERSONNEL, SAMPLE1_EXPECTED_PERFORMANCE,
    SAMPLE1_EXPECTED_PM,
)


def test_recommend_selects_sample1_ground_truth():
    """선택 메커니즘 검증: LLM(Fake)이 고른 팀/실적 ∩ 규칙필터 = 최종 선택.
    실제 Claude로 정답과 일치하는지는 별도 EVAL(네트워크 필요, CI 분리)."""
    path = find_db_path(".")
    people = load_personnel(path)
    perfs = load_performance(path)
    # Fake: 호출1=인력 선택, 호출2=실적 선택 (recommend는 인력→실적 순 호출)
    personnel_pick = [{"ref": n, "rationale": "역할 적합"} for n in SAMPLE1_EXPECTED_PERSONNEL]
    perf_pick = [{"ref": t, "rationale": "유사 행사 실적"} for t in SAMPLE1_EXPECTED_PERFORMANCE]
    fake = FakeLLMAdapter([personnel_pick, perf_pick])

    result = recommend(people, perfs, SAMPLE1_REQ, fake)

    # 매처가 정답 '부분집합'을 선택한다 (전체 주석이 아니라). 공허 통과 방지.
    assert {r.ref for r in result["personnel"]} == SAMPLE1_EXPECTED_PERSONNEL
    assert {r.ref for r in result["performance"]} == SAMPLE1_EXPECTED_PERFORMANCE
    pm = [r for r in result["personnel"] if r.is_pm_candidate]
    assert any(r.ref == SAMPLE1_EXPECTED_PM for r in pm)  # PM 후보 표시(자동확정 아님)
    assert all(r.rationale for r in result["personnel"])  # 근거 필수


def test_recommend_excludes_llm_pick_failing_rule_filter():
    """LLM이 골라도 규칙필터(금액) 미달 실적은 최종 선택에서 제외 — 하이브리드 교집합."""
    path = find_db_path(".")
    path = find_db_path(".")
    people, perfs = load_personnel(path), load_performance(path)
    fake = FakeLLMAdapter([[], [{"ref": "존재하지않는소액실적", "rationale": "x"}]])
    result = recommend(people, perfs, SAMPLE1_REQ, fake)
    assert "존재하지않는소액실적" not in {r.ref for r in result["performance"]}
```

> 설계 노트(P1 반영): 매처는 **부분집합을 선택**한다 — 완성본이 7인력·8실적을 골랐듯. 인력은 규칙(경력 3년↑)으로 하드 컷하지 않고 전체를 LLM에 후보로 주어 팀(역할 충족)을 고르게 하고, 경력 미충족자는 근거에 `[경력 3년 미만 참고]`만 단다(완성본의 박소영 2년11개월 포함과 일치). 실적은 금액 규칙 통과분만 후보로 좁힌 뒤 LLM 유사도 선택과 **교집합**. 단위테스트는 Fake로 선택 메커니즘을 검증하고, 실제 Claude로 정답과 일치하는지는 **별도 EVAL**(네트워크, CI 분리)로 둔다 — Fake로 정답을 주입한 테스트는 메커니즘 검증이지 품질 검증이 아니다. PM 후보는 직위·총괄경력 휴리스틱으로 1명 표시하되 자동 확정 금지.

- [ ] **Step 2: 실패 확인**

Run: `python -m pytest tests/test_matcher_sample1.py -v`
Expected: FAIL (ImportError: recommend)

- [ ] **Step 3: 최소 구현** — `src/bidding_agent/matcher/recommend.py`

```python
from bidding_agent.models import Recommendation, Requirements
from bidding_agent.matcher.rules import filter_personnel, filter_performance
from bidding_agent.llm.adapter import LLMAdapter


def build_personnel_prompt(candidates, req: Requirements) -> str:
    lines = [f"- {p.name} ({p.position}, 경력 {p.career_total_months}개월, 담당 {p.duty})"
             for p in candidates]
    return (
        f"공고: {req.task_name}\n요건: 업무경력 {req.min_career_months}개월 이상 우대.\n"
        "아래 후보 중 본 사업 팀에 투입할 인력만 골라 각자 1~2줄 근거를 달아라.\n"
        + "\n".join(lines)
        + '\n선택된 인력만 JSON 배열 [{"ref": 성명, "rationale": 근거}] 로 응답.'
    )


def build_performance_prompt(candidates, req: Requirements) -> str:
    lines = [f"- {p.task_name} ({p.amount}원, {p.start}~{p.end}, {p.category})"
             for p in candidates]
    return (
        f"공고: {req.task_name}\n요건: 단일행사 {req.similar_min_amount}원 이상 유사실적.\n"
        "아래 후보 중 본 공고와 유사한 실적만 골라 각자 1~2줄 근거를 달아라.\n"
        + "\n".join(lines)
        + '\n선택된 실적만 JSON 배열 [{"ref": 사업명, "rationale": 근거}] 로 응답.'
    )


def _pick_pm(people):
    senior = [p for p in people if any(t in p.position for t in ("팀장", "본부장", "이사"))]
    pool = senior or people
    return max(pool, key=lambda p: p.career_total_months) if pool else None


def recommend(people, perfs, req: Requirements, llm: LLMAdapter) -> dict:
    """규칙 필터(정량) ∩ LLM 선택(유사도)을 교집합해 '부분집합'을 선택한다.
    인력은 전체를 후보로(역할 충족 위주), 실적은 금액 규칙 통과분만 후보로 LLM에 제시.
    호출 순서 고정: 인력 → 실적 (FakeLLMAdapter 큐 순서와 일치)."""
    qualified = {p.name for p in filter_personnel(people, req)}  # 경력 요건 충족(근거용)
    name_to_person = {p.name: p for p in people}
    pm = _pick_pm(people)

    picked_personnel = llm.rank_with_rationale(build_personnel_prompt(people, req))

    qual_perf = {p.task_name for p in filter_performance(perfs, req)}
    perf_candidates = [p for p in perfs if p.task_name in qual_perf]
    picked_perf = llm.rank_with_rationale(build_performance_prompt(perf_candidates, req))

    personnel = []
    for d in picked_personnel:
        ref = d.get("ref")
        if ref not in name_to_person:           # DB에 없는 이름은 생성 금지로 배제
            continue
        note = "" if ref in qualified else " [경력 3년 미만 참고]"
        personnel.append(Recommendation(
            kind="personnel", ref=ref,
            rationale=(d.get("rationale", "") + note).strip(),
            is_pm_candidate=(pm is not None and ref == pm.name),
        ))

    performance = []
    for d in picked_perf:
        ref = d.get("ref")
        if ref not in qual_perf:                # 규칙필터 미통과 LLM 선택은 배제(교집합)
            continue
        performance.append(Recommendation(
            kind="performance", ref=ref, rationale=d.get("rationale", "")))

    return {"personnel": personnel, "performance": performance}
```

- [ ] **Step 4: 통과 확인**

Run: `python -m pytest tests/test_matcher_sample1.py -v`
Expected: PASS (2 passed). 정답 부분집합(7인력==·8실적==) 선택 + PM 허지수 후보 + 교집합 가드.

> 만약 `test_recommend_selects_sample1_ground_truth`의 실적 set이 안 맞으면, DB4 실제 과업명과 `SAMPLE1_EXPECTED_PERFORMANCE`(완성본 표기) 차이일 가능성이 높다. `load_performance()` 출력에서 실제 과업명을 확인해 픽스처를 DB 표기로 맞춘다.

- [ ] **Step 5: 전체 테스트 + 커밋**

```bash
python -m pytest -v
git add src/bidding_agent/matcher/recommend.py tests/fixtures/ tests/test_matcher_sample1.py
git commit -m "feat: matcher selects subset via rule filter ∩ LLM, validated vs sample1"
```

---

## 후속 플랜 (별도 작성)

1. **문서 파싱** — 공고/서식 PDF(pdfplumber) + 제안요청서 .hwp(pyhwp/olefile)에서 `Requirements` 추출. 본 플랜의 픽스처를 대체.
2. **HWPX 생성** — python-hwpx로 서식2-1~2-6 + 붙임 재현, 승인 데이터 채움 (ADR-0007). 근거 없는 칸 `[확인 필요]`.
3. **HITL + 오케스트레이터** — 추천→승인→생성 흐름 (ADR-0005).
4. **웹앱** — FastAPI 업로드/다운로드 + 승인 화면 (ADR-0006).
5. **샘플2~5 회귀** — 매처를 나머지 샘플 완성본으로 일반화 검증.
6. **[→EVAL] 실제 LLM 품질 평가** — `ClaudeAdapter`로 샘플1~5를 실제 호출해 산출 선택이 완성본 정답과 일치하는지 채점. 네트워크 필요 → CI 단위테스트와 분리(`@pytest.mark.eval`, 키 있을 때만). 단위테스트(Fake)는 선택 메커니즘만 검증하므로 품질은 이 EVAL이 담당.

## Self-Review

- **Spec coverage:** PRD §4 ①공고파싱=후속1, ②매칭·추천=본 플랜 Task4-6, ③HWPX=후속2, ④HITL=후속3, ⑤웹앱=후속4. 본 플랜은 ②에 집중(PRD Phase 1). ✔
- **Placeholder scan:** 모든 Step에 실제 코드/명령 포함. Task3는 헤더명 매핑으로 위치 의존 제거(P2 반영). 잔여 검증점: 실적 픽스처 표기 ↔ DB4 실제 과업명(Step4 노트). ✔
- **Type consistency:** `Recommendation`/`Requirements`/레코드 필드명이 Task2 정의와 Task4-6에서 일치. `rank_with_rationale` 시그니처(`list[dict]`) Task5↔Task6 일치. `FakeLLMAdapter(list[list[dict]])` 큐 시맨틱이 Task6 호출 순서(인력→실적)와 정합. ✔
- **P1 검증 강도(eng-review):** 매처가 부분집합을 '선택'하고 테스트가 `==`로 정답 일치를 강제 → 공허 통과 해소. 품질은 [→EVAL]로 분리. ✔

## 엔지니어링 리뷰 산출물

### NOT in scope (의도적 연기)
- 문서 파싱(PDF/.hwp) — 후속1. Requirements는 본 플랜에서 픽스처로 주입.
- HWPX 생성 — 후속2(ADR-0007).
- HITL·오케스트레이터·웹앱 — 후속3·4.
- 실제 LLM 품질 채점 — 후속6 [→EVAL]. 단위테스트는 선택 메커니즘만.
- `ClaudeAdapter`의 견고한 JSON 추출(프롬프트가 prose로 감쌀 때) — 실제 LLM 경로(EVAL)에서 강화. PoC 단위테스트는 Fake라 무관.

### What already exists
- 없음(greenfield). 재사용 가능한 기존 코드 없음 — 신규 구축이 맞다.
- 단, DB 스키마·정답은 이미 확보(`docs/fixtures-sample1.md`, CONTEXT) → 픽스처로 재사용.

### Failure modes (신규 코드패스)
| 코드패스 | 실패 방식 | 테스트 | 에러처리 | 가시성 |
|---|---|---|---|---|
| `_col` 헤더 누락 | KeyError | △(간접) | raise | **명시적**(loud) ✔ |
| `parse_career`/`_to_int` 파싱불가 | 0 반환 | ✔(edge) | 기본값 | 조용함 — 단 0은 필터에서 탈락이라 안전측 |
| `recommend` LLM ref가 DB에 없음 | 스킵 | ✔(가짜실적) | 의도된 배제(생성금지) | 조용함(설계상 정상) |
| `ClaudeAdapter` JSON 깨짐 | json.loads 예외 | ✗(EVAL) | 없음 | raise — EVAL에서 강화 대상 |
- **critical gap 0건**: 조용한 실패 중 무근거 데이터 유입 경로 없음(DB 없는 ref는 배제, 미달 실적은 교집합에서 제외).

### Parallelization
```
Lane A (foundation, 순차): Task1 → Task2
Lane B (Task2 후 병렬):    Task3 (db/)   ┐
                           Task5 (llm/)   ┘  ← 서로 독립 모듈, 동시 가능
Lane C (Task3·4·5 후):     Task4 (matcher/) → Task6 (matcher/)  ← matcher/ 공유라 순차
```
- 충돌 주의: Task4·6 모두 `matcher/` → 같은 레인 순차. Task3·5는 완전 독립.

## GSTACK REVIEW REPORT

> 주: 이 환경은 git 저장소가 아니고 gstack 바이너리/텔레메트리/대시보드가 동작하지 않아, 해당 인프라(review-log·dashboard·outside-voice codex)는 생략하고 리뷰 본질만 수행함.

| Review | Trigger | Why | Runs | Status | Findings |
|--------|---------|-----|------|--------|----------|
| Eng Review | `/plan-eng-review` | Architecture & tests (required) | 1 | issues_found→folded | 2×P1, 3×P2 모두 반영 |

- **VERDICT:** ENG CLEARED — P1(매처 공허검증) 재설계 + P2(헤더매핑·경력의미·LLM테스트) 반영 완료. 구현 진행 가능.
- **Outside voice:** 생략(codex 미설치/비-git 환경).

NO UNRESOLVED DECISIONS
