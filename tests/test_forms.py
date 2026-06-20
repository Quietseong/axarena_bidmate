from hwpx.document import HwpxDocument

from bidding_agent.db.loader import find_db_path
from bidding_agent.llm.adapter import FakeLLMAdapter
from bidding_agent.models import Requirements
from bidding_agent.orchestrator import build_completion_draft
from bidding_agent.render.forms import (
    _delegate, _poa_section, _pledge_section, _SIGN_DATE, _DISCLAIMER,
    render_registration_forms,
)
from bidding_agent.slots import Agent, CompanyInfo
from tests.fixtures.sample1_requirements import SAMPLE1_REQ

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
    assert txt.count("[확인 필요]") == 4   # 상호·주소·대표자·사업자번호 4개 슬롯 전부 갭
    assert _DISCLAIMER in txt              # 청렴서약서 상단 디스클레이머 존재


def test_client_org_missing_is_confirm():
    req = Requirements(task_name="t", min_career_months=36,
                       similar_min_amount=1, similar_window_months=36)  # client_org="" 기본
    txt = _all_text(_pledge_section(_company(), req))
    assert "[확인 필요]" in txt  # 발주처 자리


def test_signature_date_is_blank_not_confirm():
    txt = _all_text(_pledge_section(_company(), REQ))
    assert _SIGN_DATE in txt          # 작성일은 공란 placeholder
    assert "[확인 필요]" not in txt    # 데이터 완비 시 날짜를 갭으로 취급하지 않음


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
    assert "010-1111-2222" in txt          # 대리인 연락처 채움
    assert txt.count("[확인 필요]") == 2   # 대표자 생년월일 + 대리인 주소(DB 미보유)만 갭
    assert _DISCLAIMER in txt              # 위임장 상단 디스클레이머 존재


def test_poa_no_delegate_marks_confirm():
    txt = _all_text(_poa_section(_company(), None, REQ))
    assert "[확인 필요]" in txt
    assert "대리인이 지정되지 않" in txt
    assert txt.count("[확인 필요]") == 6   # 대표자 생년월일 1 + 대리인 5칸 전부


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
