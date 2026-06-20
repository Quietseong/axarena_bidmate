from bidding_agent.db.loader import find_db_path
from bidding_agent.db.transcribe import (
    load_company_info, load_history, load_financials, load_agents, load_sanctions,
)

PATH = find_db_path(".")


def test_company_info_core_fields():
    c = load_company_info(PATH)
    assert c.name == "㈜인트윈"
    assert c.ceo == "최세헌"
    assert c.biz_reg_no == "123-86-45678"
    assert "영등포구" in c.address
    assert c.get("직원수 (상근)") == "32"


def test_history_filters_exposed_and_parses_year():
    h = load_history(PATH)
    assert len(h) >= 7
    assert h[0].year == 2014 and h[0].month == 7
    assert "설립" in h[0].content
    assert all(isinstance(x.year, int) for x in h)


def test_financials_items_years_and_credit_rating():
    f = load_financials(PATH)
    assert 2024 in f.years
    assert int(f.value("매출액", 2024)) == 8200000  # 천원
    assert f.credit_rating == "BBB+"


def test_agents_loaded_from_header_row_one():
    a = load_agents(PATH)
    names = {x.name for x in a}
    assert {"김중헌", "이하정", "한도윤"} <= names
    assert len(a) == 3
    assert all(x.can_delegate for x in a)


def test_sanctions_reflects_db_truthfully():
    """무근거 생성 금지의 반대 — DB에 '있음'이면 있다고 사실대로 전사."""
    s = load_sanctions(PATH)
    assert s.has_sanction is True       # DB7 제재 여부 = '있음'
    assert s.nara_restricted is False   # 나라장터 제한 = '아니오'
    assert "지연" in s.reason
