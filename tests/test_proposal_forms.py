"""서식 2-x 구조 일치 렌더러 테스트 (Phase 8). Fake 어댑터 → 결정적·무네트워크."""
from hwpx.document import HwpxDocument

from bidding_agent.db.loader import find_db_path
from bidding_agent.llm.adapter import FakeLLMAdapter
from bidding_agent.orchestrator import build_completion_draft
from bidding_agent.render import proposal_forms as pf
from tests.fixtures.sample1_requirements import SAMPLE1_REQ

PATH = find_db_path(".")


def _draft():
    fake = FakeLLMAdapter([
        [{"ref": n, "rationale": "행사 운영 적합"} for n in ("정해린", "허지수", "김정민")],
        [{"ref": t, "rationale": "유사 운영 실적"}
         for t in ("강서구 청년창업 지원센터 운영 위탁", "1인 창조기업 판로개척 프로그램 운영")],
    ])
    return build_completion_draft(PATH, SAMPLE1_REQ, fake)


# ---------------------------------------------------------------- helpers
def test_helpers():
    assert pf.TEXT_WIDTH > 40000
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


# ---------------------------------------------------------------- 서식별
def test_self_eval_2_2_columns_and_flag():
    doc = pf._new_doc()
    t, flags = pf._self_eval_2_2(doc, _draft())
    assert t.column_count == 5
    header = [t.cell(0, c).text for c in range(5)]
    assert header == ["항목", "세부항목", "배점", "평점", "비고"]
    assert any("배점표" in f for f in flags)


def test_general_2_3_builds_two_tables():
    doc = pf._new_doc()
    pf._general_2_3(doc, _draft())
    assert pf._table_count(doc) >= 2


def test_org_attach_flags_and_structure():
    doc = pf._new_doc()
    flags = pf._org_attach(doc, _draft())
    assert any("인력현황" in f for f in flags)
    assert pf._table_count(doc) >= 2


def test_perf_table_has_no_rationale_column_but_appendix_does():
    doc = pf._new_doc()
    pf._performance_2_4(doc, _draft())
    t = pf._last_table(doc)
    assert t.column_count == 6
    header = [t.cell(0, c).text for c in range(6)]
    assert "추천근거" not in header
    assert "연번" in header and "발주처" in header

    doc2 = pf._new_doc()
    pf._review_appendix(doc2, _draft())
    t2 = pf._last_table(doc2)
    hdr2 = [t2.cell(0, c).text for c in range(t2.column_count)]
    assert "추천근거" in hdr2


def test_roster_2_6_columns_and_rowcount():
    draft = _draft()
    doc = pf._new_doc()
    pf._roster_2_6(doc, draft)
    t = pf._last_table(doc)
    assert t.column_count == 9
    hdr = [t.cell(0, c).text for c in range(9)]
    assert "참여율(%)" in hdr and "연령" in hdr
    assert t.row_count == 1 + len(draft.personnel)


def test_cv_attach_two_tables_per_person():
    draft = _draft()
    doc = pf._new_doc()
    pf._cv_attach(doc, draft)
    assert pf._table_count(doc) == 2 * len(draft.personnel)


# ---------------------------------------------------------------- 통합
def test_render_proposal_forms_saves_and_all_tables_fixed_width(tmp_path):
    out = str(tmp_path / "p.hwpx")
    res = pf.render_proposal_forms(_draft(), out)
    assert res == out

    doc = HwpxDocument.open(out)
    tables = pf._all_tables(doc)
    assert tables, "no tables in output"
    for t in tables:
        total = sum(t.cell(0, c).width for c in range(t.column_count))
        assert total == pf.TEXT_WIDTH

    text = doc.export_text()
    for token in ("정량적 평가", "검토용 초안", "참여율", "검토 부록", "추천근거"):
        assert token in text
