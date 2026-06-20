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


def render_registration_forms(draft: CompletionDraft, out_path: str) -> str:
    """위임장 + 청렴서약서를 입찰등록서류 HWPX로 저장하고 경로 반환. (HITL 검토용 초안)"""
    children = [Heading(1, f"입찰등록서류 (검토용 초안) — {_slot(draft.req.task_name)}")]
    children += _poa_section(draft.company, _delegate(draft.agents), draft.req)
    children += _pledge_section(draft.company, draft.req)
    Document(sections=[Section(children=children)]).save_to_path(out_path)
    return out_path
