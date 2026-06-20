"""서식 PDF 자동 채우기 엔진 테스트. 순수 로직 단위 + 실제 서식.pdf 통합."""
import os
import unicodedata

import pytest
from hwpx.document import HwpxDocument

from bidding_agent.db.loader import find_db_path
from bidding_agent.draft import SelectedPerformance
from bidding_agent.llm.adapter import FakeLLMAdapter
from bidding_agent.models import PerformanceRecord
from bidding_agent.orchestrator import build_completion_draft
from bidding_agent.render import form_filler as ff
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


def _find_seosik():
    for root, _dirs, files in os.walk("."):
        for f in files:
            if unicodedata.normalize("NFC", f) == "서식.pdf" and "1" in unicodedata.normalize(
                    "NFC", os.path.basename(root)):
                return os.path.join(root, f)
    return None


# ---------------------------------------------------------------- 순수 로직
def test_norm_strips_all_whitespace():
    assert ff._norm("회 사 명") == "회사명"
    assert ff._norm("참여율 (%)") == "참여율(%)"


def test_fill_kv_row_fills_cell_after_label():
    row = ["회 사 명", "", "대 표 자", ""]
    out = ff._fill_kv_row(row, {"회사명": "㈜인트윈", "대표자": "최세헌"})
    assert out == ["회 사 명", "㈜인트윈", "대 표 자", "최세헌"]


def test_fill_kv_row_skips_unknown_and_nonempty():
    row = ["미지의항목", "", "회 사 명", "기존값"]
    out = ff._fill_kv_row(row, {"회사명": "㈜인트윈"})
    assert out == ["미지의항목", "", "회 사 명", "기존값"]  # 빈칸 아니면 덮지 않음


def test_grid_signature_detection():
    assert ff._is_perf_grid([ff._norm(x) for x in ["연번", "사 업 명", "계 약 금 액", "발 주 처"]])
    assert ff._is_personnel_grid([ff._norm(x) for x in ["구분", "성 명", "참여율 (%)"]])
    assert not ff._is_perf_grid([ff._norm(x) for x in ["항목", "내용"]])


def test_perf_cell_keyword_mapping():
    sf = SelectedPerformance(
        PerformanceRecord("사업A", "발주처B", "2024.01", "2024.12", 1_000_000, "", "", {}), "근거")
    assert ff._perf_cell("연번", 0, sf) == "1"
    assert ff._perf_cell("사업명", 0, sf) == "사업A"
    assert ff._perf_cell("계약금액", 0, sf) == "1,000,000"
    assert ff._perf_cell("발주처", 0, sf) == "발주처B"


# ---------------------------------------------------------------- 통합(실 서식)
def test_extract_tables_reads_general_status_grid():
    seosik = _find_seosik()
    if not seosik:
        pytest.skip("서식.pdf 없음")
    tables = ff.extract_tables(seosik)
    assert tables, "표 미검출"
    # 일반현황 페이지: '회사명' 라벨을 포함하는 표가 있어야 함
    assert any(any("회사명" in ff._norm(c) for row in t.grid for c in row) for t in tables)


def test_fill_form_produces_filled_fixed_width_hwpx(tmp_path):
    seosik = _find_seosik()
    if not seosik:
        pytest.skip("서식.pdf 없음")
    draft = _draft()
    out = str(tmp_path / "filled.hwpx")
    assert ff.fill_form(seosik, draft, out) == out

    doc = HwpxDocument.open(out)
    tables = pf._all_tables(doc)
    assert tables
    for t in tables:                       # 모든 표 외곽폭 고정
        total = sum(t.cell(0, c).width for c in range(t.column_count))
        assert total == pf.TEXT_WIDTH

    text = doc.export_text()
    assert draft.company.name in text                       # KV 채움(일반현황)
    assert any(sp.record.name in text for sp in draft.personnel)  # 그리드 채움(보유인력명부)
