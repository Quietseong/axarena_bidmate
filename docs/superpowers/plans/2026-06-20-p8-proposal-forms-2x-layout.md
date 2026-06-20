# 서식 2-x 구조 일치 렌더링 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax.

**Goal:** 샘플1 완성본.pdf(서식 2-1~2-6 + 붙임 2종) 구조에 일치하는 HWPX 렌더러를 만들어 `out/완성본_초안_샘플1.hwpx`를 산출한다.

**Architecture:** 선언적 builder `Table` 노드는 표 전체폭을 노출하지 않으므로(기본폭=열수×7200), 하위 `HwpxDocument` API(`add_table(rows,cols,width=TEXT_WIDTH)`)를 직접 호출해 모든 표를 동일 외곽폭으로 고정한다. 신규 모듈 `render/proposal_forms.py`에 공용 헬퍼 + 서식당 함수 1개. 엔트리 `examples/run_sample1.py`를 교체.

**Tech Stack:** Python 3.13, python-hwpx 2.11.1, pytest. 실 파이썬 `C:/Users/ys/AppData/Local/Programs/Python/Python313/python.exe`.

## Global Constraints

- 테스트 실행: `PYTHONUTF8=1 PYTHONPATH=src <python> -m pytest -q`
- 생성 금지: 데이터 부재 시 `_CONFIRM = "[확인 필요]"`, 모호 매핑은 `[해석 주의]`(둘 다 반환 flags에도 집계).
- 하드코딩 금지: 모든 값은 `CompanyInfo.fields` / `PersonnelRecord.raw` 헤더명으로 조회. 2-2 배점커브는 sample1 값 하드코딩 안 함.
- 폭 상수: `TEXT_WIDTH = 59528 - 2*round(20*7200/25.4)`(A4폭−좌우여백20mm). 모든 표 외곽폭 == TEXT_WIDTH 불변식.
- 추천근거는 서식 컬럼에 넣지 않고 문서 말미 "검토 부록"에만.
- 현행 `render/hwpx_renderer.py`는 보존(삭제 보류). `forms.py`(서약/위임)는 무관, 건드리지 않음.

---

### Task 1: 공용 렌더 코어 (constants + helpers)

**Files:**
- Create: `src/bidding_agent/render/proposal_forms.py`
- Test: `tests/test_proposal_forms.py`

**Interfaces:**
- Produces:
  - `TEXT_WIDTH: int`, `_CONFIRM: str`
  - `_new_doc() -> HwpxDocument` (A4+여백 설정된 새 문서)
  - `_heading(doc, text, size=16)` / `_para(doc, text)` / `_page_break(doc)`
  - `_table(doc, header, rows, weights=None, shade_header=True) -> HwpxOxmlTable`
  - `_age_from_birth(birth: str, ref_year: int = 2026) -> int | None`
  - `_cell(v) -> str` (None/""→"", 숫자→천단위)

- [ ] **Step 1: Write the failing test**

```python
# tests/test_proposal_forms.py
import importlib
from bidding_agent.render import proposal_forms as pf


def test_text_width_and_age_helpers():
    assert pf.TEXT_WIDTH > 40000  # A4 텍스트폭(≈48190)
    assert pf._age_from_birth("1982-03-15", ref_year=2026) == 44
    assert pf._age_from_birth("", ref_year=2026) is None
    assert pf._cell(1234567) == "1,234,567"
    assert pf._cell(None) == ""


def test_table_outer_width_is_fixed():
    doc = pf._new_doc()
    t2 = pf._table(doc, ["A", "B"], [["1", "2"]], weights=[30, 70])
    t5 = pf._table(doc, ["A", "B", "C", "D", "E"], [["1", "2", "3", "4", "5"]])
    for t in (t2, t5):
        total = sum(t.cell(0, c).width for c in range(t.column_count))
        assert total == pf.TEXT_WIDTH
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONUTF8=1 PYTHONPATH=src <python> -m pytest tests/test_proposal_forms.py -q`
Expected: FAIL (module/attr not found)

- [ ] **Step 3: Write minimal implementation**

```python
"""서식 2-x 구조 일치 렌더러 (Phase 8, Option 3 1차) — CompletionDraft → 완성본 초안 HWPX.

builder Table 노드는 표 전체폭을 노출하지 않으므로(기본폭=열수×7200) 하위 HwpxDocument
API로 add_table(width=TEXT_WIDTH)를 직접 호출해 모든 표 외곽폭을 고정한다.
근거 없는 칸은 [확인 필요](생성 금지). 출력은 검토용 초안 — 최종 확정은 담당자(HITL)."""
from hwpx.document import HwpxDocument

from bidding_agent.draft import CompletionDraft

_HWP_PER_MM = 7200 / 25.4
_A4_W, _A4_H = 59528, 84188
_MARGIN = round(20 * _HWP_PER_MM)
TEXT_WIDTH = _A4_W - 2 * _MARGIN
_CONFIRM = "[확인 필요]"
_NOTE = "[해석 주의]"


def _new_doc() -> HwpxDocument:
    doc = HwpxDocument.new()
    doc.set_page_size(width=_A4_W, height=_A4_H, orientation="PORTRAIT")
    doc.set_page_margins(left=_MARGIN, right=_MARGIN, top=_MARGIN, bottom=_MARGIN)
    return doc


def _heading(doc, text, size=16):
    cid = doc.ensure_run_style(bold=True, size=size, font="함초롬바탕")
    doc.add_paragraph(text, char_pr_id_ref=cid, inherit_style=False)


def _para(doc, text):
    doc.add_paragraph(text, inherit_style=False)


def _page_break(doc):
    doc.add_paragraph("", pageBreak="1", inherit_style=False)


def _cell(v) -> str:
    if v in (None, ""):
        return ""
    try:
        f = float(v)
        return f"{int(f):,}" if f == int(f) else f"{f:.2f}"
    except (ValueError, TypeError):
        return str(v)


def _table(doc, header, rows, weights=None, shade_header=True):
    table_rows = ([list(header)] if header else []) + [list(r) for r in rows]
    ncol = max(len(r) for r in table_rows)
    t = doc.add_table(len(table_rows), ncol, width=TEXT_WIDTH)
    for ri, row in enumerate(table_rows):
        for ci, val in enumerate(row):
            t.cell(ri, ci).text = "" if val in (None, "") else str(val)
    if header and shade_header:
        for ci in range(ncol):
            t.set_cell_shading(0, ci, "EAF1FB")
    if weights:
        t.set_column_widths(weights)
    return t


def _age_from_birth(birth: str, ref_year: int = 2026):
    s = str(birth or "").strip()
    if len(s) < 4 or not s[:4].isdigit():
        return None
    return ref_year - int(s[:4])
```

- [ ] **Step 4: Run test to verify it passes**

Run: `PYTHONUTF8=1 PYTHONPATH=src <python> -m pytest tests/test_proposal_forms.py -q`
Expected: PASS

- [ ] **Step 5: Commit** `git add -A && git commit -m "feat(render): proposal_forms core helpers (fixed-width tables)"`

---

### Task 2: 서식 2-1 표지 + 2-2 자기평가표

**Files:** Modify `src/bidding_agent/render/proposal_forms.py`; Test `tests/test_proposal_forms.py`

**Interfaces:**
- Produces: `_cover_2_1(doc, draft)`, `_self_eval_2_2(doc, draft) -> list[str]`(flags)

**Spec:**
- 2-1: `_heading(용역명)`, `_para("정량적 평가")`, `_table(["접수번호","원본/사본"], [["","□원본 □사본"]])`, `_para(업체명)`.
- 2-2: 컬럼 `["항목","세부항목","배점","평점","비고"]`. 행:
  - 참여인력 / `경력 {req.min_career_months//12}년 이상 투입인력 수` / `_CONFIRM`(배점커브 미파싱) / `_CONFIRM` / `자동집계: {career_ge_count}명`
  - 유사사업수행실적 / `단일 {req.similar_min_amount:,}원 이상 최근3년 건수` / `_CONFIRM` / `_CONFIRM` / `자동집계: {perf_count}건`
  - 재정상태 / `기업신용평가등급` / `_CONFIRM` / `_CONFIRM` / `신용등급: {credit_rating or _CONFIRM}`
  - 사회적책임 / `체불사업주 명단` / `_CONFIRM` / `_CONFIRM` / `_CONFIRM`
  - 합계 / "" / "" / `_CONFIRM` / ""
  - flags += [`f"{_NOTE} 자기평가표 배점/평점은 공고 서식 배점표 기준 대조 필요"`]

- [ ] **Step 1: Failing test**

```python
def _draft():
    from examples.run_sample1 import build_draft  # Task 8에서 보장되는 헬퍼
    return build_draft()


def test_self_eval_has_official_columns_and_autocount():
    doc = pf._new_doc()
    flags = pf._self_eval_2_2(doc, _draft())
    # 표가 5컬럼(항목/세부항목/배점/평점/비고)
    t = pf._last_table(doc)
    assert t.column_count == 5
    assert any("배점표" in f for f in flags)
```

- [ ] **Step 2:** Run → FAIL.
- [ ] **Step 3:** Implement `_cover_2_1`, `_self_eval_2_2`, and a test util `_last_table(doc)` returning the last `<hp:tbl>` wrapped as `HwpxOxmlTable` (or track returned table). Simpler: have `_self_eval_2_2` return `(table, flags)`; adjust test to use returned table.

```python
def _cover_2_1(doc, draft):
    req, c = draft.req, draft.company
    _heading(doc, req.task_name or _CONFIRM, size=20)
    _para(doc, "정량적 평가")
    _table(doc, ["접수번호", "원본/사본"], [["", "□ 원본   □ 사본"]], weights=[50, 50])
    _para(doc, f"업체명: {c.name or _CONFIRM}")


def _self_eval_2_2(doc, draft):
    req, d = draft.req, draft
    yrs = req.min_career_months // 12
    rows = [
        ["참여인력", f"경력 {yrs}년 이상 투입인력 수", _CONFIRM, _CONFIRM,
         f"자동집계: {d.career_ge_count}명"],
        ["유사사업수행실적", f"단일 {req.similar_min_amount:,}원 이상 최근3년 건수",
         _CONFIRM, _CONFIRM, f"자동집계: {d.perf_count}건"],
        ["재정상태", "기업신용평가등급", _CONFIRM, _CONFIRM,
         f"신용등급: {d.financials.credit_rating or _CONFIRM}"],
        ["사회적책임", "체불사업주 명단", _CONFIRM, _CONFIRM, _CONFIRM],
        ["합계", "", "", _CONFIRM, ""],
    ]
    t = _table(doc, ["항목", "세부항목", "배점", "평점", "비고"], rows,
               weights=[16, 34, 14, 12, 24])
    flags = [f"{_NOTE} 자기평가표 배점/평점은 공고 서식 배점표 기준 대조 필요"]
    return t, flags
```
Adjust test: `t, flags = pf._self_eval_2_2(...)`.

- [ ] **Step 4:** Run → PASS.
- [ ] **Step 5:** Commit `feat(render): 서식 2-1 표지 + 2-2 자기평가표`.

---

### Task 3: 서식 2-3 일반현황 및 주요연혁

**Interfaces:** Produces `_general_2_3(doc, draft)`.

**Spec:**
- 상단 2열표 `[항목,내용]` weights `[30,70]`:
  회사명=`company.name`, 대표자=`company.ceo`, 사업분야=`company.get("주요 업종/사업분야")`,
  주소=`company.address`, 전화번호=`company.phone`,
  회사설립년도=`company.get("설립일")`, 해당부문 종사기간=`_CONFIRM`. 빈 값은 `_CONFIRM`.
- 하단 `_heading("주요 연혁")` + 표 `[연도,주요연혁,비고]` weights `[16,70,14]`:
  `history`(year/content) 각 행 `[f"{h.year}년", h.content, h.category]`. 없으면 `[[_CONFIRM]*3]`.

- [ ] **Step 1: Failing test**
```python
def test_general_2_3_company_rows():
    doc = pf._new_doc()
    pf._general_2_3(doc, _draft())
    # 상단표에 회사명 행 존재 (전사 슬롯 채움)
    # 통합 검증은 Task 8 출력 텍스트로 확인 — 여기선 호출 무오류 + 표 2개 이상
    assert pf._table_count(doc) >= 2
```
(`_table_count(doc)` = `len(doc.sections[0]... tbl)`; 구현은 element findall 카운트.)

- [ ] **Step 2:** FAIL. **Step 3:** implement `_general_2_3` + `_table_count`. **Step 4:** PASS. **Step 5:** Commit.

---

### Task 4: 붙임 인력현황 및 수행조직 업무분장

**Interfaces:** Produces `_org_attach(doc, draft) -> list[str]`(flags).

**Spec:**
- `_heading("인력 현황 (제출일 기준)")` + 4열표 `[구분,인원(명),구분,인원(명)]`:
  선택 personnel을 직위로 분류: 경영진(직위에 "대표/이사/본부장" 포함) vs 사무직(그 외). 행:
  `["경영진", n_exec, "사무직", n_office]`, `["기타", _CONFIRM, "계", len(personnel)]`.
  flags += [`f"{_NOTE} 인력현황은 선택 인력 기준 집계 — 전체 회사 인원은 담당자 확인"`].
- `_heading("사업 수행조직 및 업무분장 (제출일 기준)")`:
  `_table(["사업총괄관리자"], [[pm_name]])` (pm=`pm_candidate.record.name+" "+position` 또는 `_CONFIRM`).
  부문 그룹: 선택 personnel을 `record.dept`로 그룹(부문 라벨). 부문명 헤더행 + 각 셀에 멤버 줄바꿈 적재:
  `_table(부문명리스트, [[ "\n".join(members) ... ]])`. 부문 라벨 모호 가능 → flags += [`{_NOTE} 수행조직 부문 라벨은 소속/부서 기준`].

- [ ] **Step 1: Failing test**
```python
def test_org_attach_flags_and_structure():
    doc = pf._new_doc()
    flags = pf._org_attach(doc, _draft())
    assert any("인력현황" in f for f in flags)
    assert pf._table_count(doc) >= 2  # 인력현황 + 수행조직(총괄/부문)
```
- [ ] **Step 2-5:** FAIL → implement → PASS → commit.

---

### Task 5: 서식 2-4 실적표 + 검토 부록(추천근거)

**Interfaces:** Produces `_performance_2_4(doc, draft)`, `_review_appendix(doc, draft)`.

**Spec:**
- 2-4 컬럼 `[연번,사업명,사업기간(납품완료일자),계약금액,발주처,비고]` weights `[8,34,20,16,16,6]`.
  `performance` 각 `i`: `[i+1, r.task_name, f"{r.start}~{r.end}", f"{r.amount:,}", r.client, ""]`.
  없으면 `[["", _CONFIRM, _CONFIRM, _CONFIRM, _CONFIRM, ""]]`. **추천근거 컬럼 없음.**
- `_review_appendix`: `_heading("[검토 부록] 추천 근거 (서식 외)")` + 표 `[구분,대상,추천근거]`:
  실적 각 `["실적", sf.record.task_name, sf.rationale or _CONFIRM]`,
  인력 각 `["인력", sp.record.name, sp.rationale or _CONFIRM]`.

- [ ] **Step 1: Failing test**
```python
def test_perf_table_has_no_rationale_column_but_appendix_does():
    doc = pf._new_doc()
    pf._performance_2_4(doc, _draft())
    t = pf._last_table(doc)
    assert t.column_count == 6
    header = [t.cell(0, c).text for c in range(6)]
    assert "추천근거" not in header and "연번" in header
    doc2 = pf._new_doc()
    pf._review_appendix(doc2, _draft())
    t2 = pf._last_table(doc2)
    hdr2 = [t2.cell(0, c).text for c in range(t2.column_count)]
    assert "추천근거" in hdr2
```
(`_last_table(doc)`: element findall `f"{{{_HP}}}tbl"` 마지막을 `HwpxOxmlTable`로 래핑하는 테스트 유틸 — 구현 시 `from hwpx.oxml._document_impl import HwpxOxmlTable, _HP` 사용.)
- [ ] **Step 2-5:** FAIL → implement (+`_last_table`,`_table_count` 유틸을 모듈에 두되 `_`접두 비공개) → PASS → commit.

---

### Task 6: 서식 2-6 보유인력 총괄 명부

**Interfaces:** Produces `_roster_2_6(doc, draft)`.

**Spec:**
- 컬럼 `[구분,분야,성명,연령,직위,최종학력,자격증,해당분야 근무경력,참여율(%)]`
  weights `[8,12,12,8,10,12,14,16,8]`.
- 각 선택 personnel `sp`: 구분=`"전담참여"`, 분야=`"사업책임자" if sp.is_pm_candidate else (record.dept or _CONFIRM)`,
  성명=`record.name`, 연령=`_age_from_birth(record.raw.get("생년월일\n(YYYY-MM-DD)","")) or _CONFIRM`,
  직위=`record.position`, 최종학력=`record.edu_degree`, 자격증=`record.certs or _CONFIRM`,
  근무경력=`f"{m//12}년 {m%12}개월"`, 참여율=`_CONFIRM`.
- 첫 데이터행 구분셀만 "전담참여", 나머지는 "" (수기 병합 대체) — 또는 `merge_cells`로 세로병합.
  단순화: 첫 행만 "전담참여" 텍스트, 이후 공란.

- [ ] **Step 1: Failing test**
```python
def test_roster_columns_and_rows():
    doc = pf._new_doc()
    pf._roster_2_6(doc, _draft())
    t = pf._last_table(doc)
    assert t.column_count == 9
    hdr = [t.cell(0, c).text for c in range(9)]
    assert "참여율(%)" in hdr and "연령" in hdr
    draft = _draft()
    assert t.row_count == 1 + len(draft.personnel)
```
- [ ] **Step 2-5:** FAIL → implement → PASS → commit.

---

### Task 7: 붙임 참여인력 이력사항 (인별)

**Interfaces:** Produces `_cv_attach(doc, draft)`.

**Spec:** 선택 personnel 각 1블록(+`_page_break` 사이):
- 헤더 2열표 `[항목,내용]`: 성명, 소속(`record.dept`), 직책(`record.position`), 연령, 해당분야근무경력, 자격증, 본사업참여분야(`record.duty`), 본사업참여기간(`_CONFIRM`), 본사업참여율(`_CONFIRM`).
- `_heading("주요 경력")` + 표 `[사업명,참여기간,담당업무,발주처,비고]` 1행 `[[_CONFIRM]*5]`(인별 이력 DB부재).

- [ ] **Step 1: Failing test**
```python
def test_cv_attach_one_block_per_person():
    doc = pf._new_doc()
    pf._cv_attach(doc, _draft())
    n = len(_draft().personnel)
    # 인별 헤더표 + 주요경력표 = 2*n 표
    assert pf._table_count(doc) == 2 * n
```
- [ ] **Step 2-5:** FAIL → implement → PASS → commit.

---

### Task 8: 조립 + 엔트리 교체 + 통합검증

**Files:** Modify `src/bidding_agent/render/proposal_forms.py`(add `render_proposal_forms`), `examples/run_sample1.py`(refactor: expose `build_draft()` + use new renderer for `완성본_초안_샘플1.hwpx`); Test `tests/test_proposal_forms.py`.

**Interfaces:** Produces `render_proposal_forms(draft, out_path) -> str`.

**Spec — assemble order(각 서식 사이 `_page_break`):**
표지2-1 → 2-2 자기평가표 → 2-3 일반현황+연혁 → 붙임 인력/수행조직 → 2-4 실적표 → 2-6 보유인력명부 → 붙임 이력사항 → 검토 부록.
상단 고지 `_para("※ 본 산출물은 DB 기반 검토용 초안입니다. 최종 확정·제출 책임은 담당자에게 있습니다.")`.
flags 수집(자기평가/인력현황/수행조직) → 문서 말미 `_heading("검토 플래그")` + 각 `_para("- "+f)` + `draft.flags`.

```python
def render_proposal_forms(draft, out_path):
    doc = _new_doc()
    _para(doc, "※ 본 산출물은 DB 기반 검토용 초안입니다. 최종 확정·제출 책임은 담당자에게 있습니다.")
    flags = list(draft.flags)
    _cover_2_1(doc, draft); _page_break(doc)
    _, f = _self_eval_2_2(doc, draft); flags += f; _page_break(doc)
    _general_2_3(doc, draft); _page_break(doc)
    flags += _org_attach(doc, draft); _page_break(doc)
    _performance_2_4(doc, draft); _page_break(doc)
    _roster_2_6(doc, draft); _page_break(doc)
    _cv_attach(doc, draft); _page_break(doc)
    _review_appendix(doc, draft)
    if flags:
        _heading(doc, "검토 플래그 (담당자 확인 필요)")
        for fl in flags:
            _para(doc, f"- {fl}")
    doc.save_to_path(out_path)
    return out_path
```

`examples/run_sample1.py` 리팩터: 기존 draft 생성부를 `def build_draft(): ... return draft`로 추출,
`from bidding_agent.render.proposal_forms import render_proposal_forms`,
`render_proposal_forms(draft, "out/완성본_초안_샘플1.hwpx")`로 교체(기존 `render_hwpx` 호출 제거).

- [ ] **Step 1: Failing integration test**
```python
def test_render_proposal_forms_saves_and_all_tables_fixed_width(tmp_path):
    out = str(tmp_path / "p.hwpx")
    res = pf.render_proposal_forms(_draft(), out)
    assert res == out
    import os
    assert os.path.getsize(out) > 0
    # 재오픈 가능
    from hwpx.document import HwpxDocument
    doc = HwpxDocument.open(out)
    # 모든 표 외곽폭 == TEXT_WIDTH
    from hwpx.oxml._document_impl import HwpxOxmlTable, _HP
    sec = doc.sections[0]
    tbls = sec.element.findall(f".//{_HP}tbl")
    assert tbls, "no tables"
    for el in tbls:
        t = HwpxOxmlTable(el, None)
        total = sum(t.cell(0, c).width for c in range(t.column_count))
        assert total == pf.TEXT_WIDTH
```
(주의: `HwpxOxmlTable(el, None)` 래핑이 재오픈 문서에서 동작하지 않으면, 저장 직후 `doc` 객체에서 표를 모아 폭 단언으로 대체. 구현 시 동작하는 방식 선택.)

- [ ] **Step 2:** FAIL. **Step 3:** implement `render_proposal_forms` + refactor entry. **Step 4:** Run full suite `... -m pytest -q` → 전체 PASS(기존 46 + 신규). **Step 5:** Commit `feat(render): assemble 서식 2-x proposal forms + switch entry`.

- [ ] **Step 6: 실제 산출 + 시각 확인**
Run: `PYTHONUTF8=1 PYTHONPATH=src <python> examples/run_sample1.py` → `out/완성본_초안_샘플1.hwpx` 생성.
`out/_ref/*.png`(정답 페이지) 대비 구조 일치 육안 점검(컬럼/표폭/페이지구분). 차이 시 weights·라벨 조정.

---

## Self-Review

- **Spec coverage:** 2-1✓(T2) 2-2✓(T2) 2-3✓(T3) 붙임인력/조직✓(T4) 2-4✓(T5) 추천근거부록✓(T5) 2-6✓(T6) 이력사항✓(T7) 조립/엔트리/폭불변식✓(T8). 범위밖(1-x,2-5,2-7/2-8)은 의도적 제외.
- **Placeholder scan:** 각 Task에 실제 코드/컬럼/매핑 명시. `_CONFIRM`은 도메인 마커(플레이스홀더 아님).
- **Type consistency:** `_table`/`_new_doc`/`_age_from_birth`/`_last_table`/`_table_count` 명칭 전 Task 일관. `_self_eval_2_2`는 `(table, flags)` 반환, `_org_attach`는 `flags` 반환으로 통일.
