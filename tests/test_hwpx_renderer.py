from hwpx.document import HwpxDocument

from bidding_agent.db.loader import find_db_path
from bidding_agent.llm.adapter import FakeLLMAdapter
from bidding_agent.orchestrator import build_completion_draft
from bidding_agent.render.hwpx_renderer import render_hwpx
from tests.fixtures.sample1_requirements import SAMPLE1_REQ

PATH = find_db_path(".")


def _draft():
    fake = FakeLLMAdapter([
        [{"ref": n, "rationale": "행사 운영 적합"} for n in ("정해린", "허지수", "김정민")],
        [{"ref": t, "rationale": "유사 운영 실적"}
         for t in ("강서구 청년창업 지원센터 운영 위탁", "1인 창조기업 판로개척 프로그램 운영")],
    ])
    return build_completion_draft(PATH, SAMPLE1_REQ, fake)


def test_render_hwpx_writes_valid_openable_file(tmp_path):
    out = tmp_path / "완성본_초안.hwpx"
    render_hwpx(_draft(), str(out))
    assert out.exists() and out.stat().st_size > 0
    # 재오픈 가능(유효 HWPX) + 핵심 내용 포함 검증
    doc = HwpxDocument.open(str(out))
    text = doc.export_text()
    for token in ("㈜인트윈", "정해린", "강서구 청년창업 지원센터 운영 위탁",
                  "제안사 일반현황", "검토용 초안", "BBB+"):
        assert token in text


def test_render_hwpx_reflects_sanction_and_pm_truthfully(tmp_path):
    out = tmp_path / "d.hwpx"
    render_hwpx(_draft(), str(out))
    text = HwpxDocument.open(str(out)).export_text()
    assert "총괄(PM 후보)" in text        # PM 후보 표시
    assert "제재" in text and "있음" in text  # DB7 제재 사실대로
