"""직렬화기 단위테스트 (TDD) — CompletionDraft → Draft JSON 계약.
순수함수(네트워크 X). 통합 스펙 2026-06-20-bidmate-integration-design.md 참조."""
from bidding_agent.models import Requirements, PersonnelRecord, PerformanceRecord
from bidding_agent.slots import CompanyInfo, FinancialStatus, SanctionStatus, HistoryItem
from bidding_agent.draft import CompletionDraft, SelectedPersonnel, SelectedPerformance
from bidding_agent.api.serializer import to_draft_json


def _draft() -> CompletionDraft:
    req = Requirements(task_name="테스트 용역", min_career_months=36,
                       similar_min_amount=25_000_000, similar_window_months=36)
    company = CompanyInfo(fields={
        "회사명 (국문)": "(주)인트윈", "대표자명": "정대표",
        "사업자등록번호": "123-86-45678", "주소 (도로명)": "서울 강서구",
        "대표 전화": "02-000-0000", "직원수 (상근)": "48",
    })
    fin = FinancialStatus(years=[2024, 2025], items={
        "매출액": {2025: 5_240_000}, "당기순이익": {2025: 318_000},
        "자기자본비율 (%)": {2025: 42.6}, "유동비율 (%)": {2025: 168.4},
        "기업신용등급": {2025: "BB+"},
    })
    p1 = SelectedPersonnel(PersonnelRecord("1", "정해린", "수석", "사업운영본부", 152, "총괄", "", "석사"),
                           "총괄 적합", is_pm_candidate=True)
    p2 = SelectedPersonnel(PersonnelRecord("2", "강민지", "전임", "콘텐츠기획팀", 40, "홍보", "", "학사"),
                           "경력 충족")
    perf = SelectedPerformance(
        PerformanceRecord("강서구 운영 위탁", "강서구청", "2023-03", "2024-02", 480_000_000, "운영", "운영"),
        "유사실적")
    return CompletionDraft(
        req=req, company=company, history=[HistoryItem(2019, 4, "법인 설립", "설립")],
        financials=fin, agents=[],
        sanctions=SanctionStatus(False, "", "", "", "", False),
        personnel=[p1, p2], performance=[perf], career_ge_count=2, perf_count=1,
        flags=["[확인 필요] 총괄책임자(PM) 후보 미지정", "[해석 주의] 제재이력 확인"])


def test_session_and_company():
    d = to_draft_json(_draft(), is_fake=False)
    assert d["session"]["taskName"] == "테스트 용역"
    assert d["session"]["id"].startswith("BID-")
    c = d["company"]
    assert c["name"] == "(주)인트윈"
    assert c["bizRegNo"] == "123-86-45678"
    assert c["employees"] == "48"


def test_personnel_and_performance():
    d = to_draft_json(_draft(), is_fake=False)
    pm = d["personnel"][0]
    assert pm["name"] == "정해린" and pm["careerMonths"] == 152 and pm["isPm"] is True
    assert pm["position"] == "수석"
    f = d["performance"][0]
    assert f["taskName"] == "강서구 운영 위탁" and f["amount"] == 480_000_000
    assert f["client"] == "강서구청"


def test_financials_latest_year():
    d = to_draft_json(_draft(), is_fake=False)
    fin = d["financials"]
    assert fin["year"] == 2025
    assert fin["revenue"] == 5_240_000
    assert fin["creditRating"] == "BB+"


def test_flag_level_parsing():
    d = to_draft_json(_draft(), is_fake=False)
    levels = {f["level"] for f in d["flags"]}
    assert levels == {"caution", "confirm"}
    caution = next(f for f in d["flags"] if f["level"] == "caution")
    assert "[해석 주의]" not in caution["text"] and "제재" in caution["text"]


def test_stats_and_fitscore():
    d = to_draft_json(_draft(), is_fake=False)
    s = d["stats"]
    assert s["personnelCount"] == 2 and s["careerGeCount"] == 2 and s["perfCount"] == 1
    assert s["minCareerMonths"] == 36 and s["similarMinAmount"] == 25_000_000
    # 50*(2/2) + 50*(perf>0) - 10*caution(1) = 90
    assert s["fitScore"] == 90


def test_summary_note_prefers_caution():
    d = to_draft_json(_draft(), is_fake=False)
    assert d["summaryNote"]["kind"] == "caution"
    assert "제재" in d["summaryNote"]["text"]


def test_badges_reflect_llm_source():
    real = to_draft_json(_draft(), is_fake=False)
    fake = to_draft_json(_draft(), is_fake=True)
    assert any(b["tone"] == "primary" for b in real["session"]["badges"])
    assert any(b["tone"] == "neutral" for b in fake["session"]["badges"])
    assert all(b["tone"] != "primary" for b in fake["session"]["badges"])
