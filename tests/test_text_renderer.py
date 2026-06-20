"""완성본 초안 텍스트 렌더러 테스트 — 표 없이 섹션 평문 HWPX(웹 미리보기와 동일 내용)."""
from hwpx.document import HwpxDocument

from bidding_agent.db.loader import find_db_path
from bidding_agent.llm.adapter import FakeLLMAdapter
from bidding_agent.orchestrator import build_completion_draft
from bidding_agent.render import proposal_forms as pf
from bidding_agent.render.text_renderer import render_draft_text
from tests.fixtures.sample1_requirements import SAMPLE1_REQ

PATH = find_db_path(".")


def _draft():
    fake = FakeLLMAdapter([
        [{"ref": n, "rationale": "행사 운영 적합"} for n in ("정해린", "허지수", "김정민")],
        [{"ref": t, "rationale": "유사 운영 실적"}
         for t in ("강서구 청년창업 지원센터 운영 위탁",)],
    ])
    return build_completion_draft(PATH, SAMPLE1_REQ, fake)


def test_render_draft_text_is_table_free_with_sections(tmp_path):
    draft = _draft()
    out = str(tmp_path / "t.hwpx")
    assert render_draft_text(draft, out) == out

    doc = HwpxDocument.open(out)
    assert pf._table_count(doc) == 0  # 표 없음(평문)
    text = doc.export_text()
    for token in ("제안사 일반현황", "참여인력", "검토용 초안"):
        assert token in text
    assert draft.company.name in text                            # 회사정보 채워짐
    assert any(sp.record.name in text for sp in draft.personnel)  # 참여인력 채워짐
