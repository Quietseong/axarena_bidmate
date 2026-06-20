"""HWPX 렌더러 (Phase 4, ADR-0002/0007/0008) — CompletionDraft → 완성본 초안 HWPX.

python-hwpx builder로 조립한다(편집가능 빈 서식 원본이 없으므로 새로 조립).
HITL: 이 렌더는 '승인 후' 단계다 — 오케스트레이터 초안을 담당자가 승인한 뒤 호출.
근거 없는 칸은 [확인 필요]로 출력(생성 금지). 슬롯(콘텐츠)과 이 렌더(레이아웃)를 분리해
후속 Option 3(임의 서식 자동 복제)이 같은 draft 위에 얹히도록 한다."""
from hwpx.builder import Document, Section, Heading, Paragraph, Table

from bidding_agent.draft import CompletionDraft

_CONFIRM = "[확인 필요]"


def _career_str(months: int) -> str:
    return f"{months // 12}년 {months % 12}개월"


def _cell(v) -> str:
    if v in (None, ""):
        return ""
    try:
        f = float(v)
        return f"{int(f):,}" if f == int(f) else f"{f:.2f}"
    except (ValueError, TypeError):
        return str(v)


def _general_status(d: CompletionDraft) -> Table:
    c = d.company
    rows = [
        ["회사명(국문)", c.name or _CONFIRM],
        ["대표자", c.ceo or _CONFIRM],
        ["사업자등록번호", c.biz_reg_no or _CONFIRM],
        ["설립일", c.get("설립일") or _CONFIRM],
        ["주소(도로명)", c.address or _CONFIRM],
        ["대표전화", c.phone or _CONFIRM],
        ["상시 직원수", c.get("직원수 (상근)") or _CONFIRM],
        ["주요 사업분야", c.get("주요 업종/사업분야") or _CONFIRM],
    ]
    return Table(header=["항목", "내용"], rows=rows, column_widths=[30, 70])


def _personnel_table(d: CompletionDraft) -> Table:
    rows = []
    for sp in d.personnel:
        r = sp.record
        rows.append([
            "총괄(PM 후보)" if sp.is_pm_candidate else "참여",
            r.name, r.position, r.dept, r.duty,
            _career_str(r.career_total_months), r.edu_degree,
            sp.rationale or _CONFIRM,
        ])
    if not rows:
        rows = [[_CONFIRM] * 8]
    return Table(
        header=["구분", "성명", "직위", "소속", "담당업무", "근무경력", "최종학력", "추천근거"],
        rows=rows)


def _performance_table(d: CompletionDraft) -> Table:
    rows = [[
        sf.record.task_name, sf.record.client,
        f"{sf.record.start}~{sf.record.end}", f"{sf.record.amount:,}",
        sf.rationale or _CONFIRM,
    ] for sf in d.performance]
    if not rows:
        rows = [[_CONFIRM] * 5]
    return Table(header=["사업명", "발주처", "수행기간", "계약금액(원)", "추천근거"], rows=rows)


def _financial_table(d: CompletionDraft) -> Table:
    f = d.financials
    years = f.years
    items = ["매출액", "당기순이익", "총자산", "자기자본",
             "자기자본비율 (%)", "유동비율 (%)", "기업신용등급"]
    rows = [[it] + [_cell(f.value(it, y)) for y in years] for it in items]
    return Table(header=["항목(단위: 천원)"] + [f"{y}년" for y in years], rows=rows)


def _history_table(d: CompletionDraft) -> Table:
    rows = [[f"{h.year}.{h.month:02d}", h.content, h.category] for h in d.history]
    if not rows:
        rows = [[_CONFIRM] * 3]
    return Table(header=["연월", "연혁 내용", "구분"], rows=rows)


def _sanction_table(d: CompletionDraft) -> Table:
    s = d.sanctions
    rows = [
        ["최근 3년 제재 여부", "있음" if s.has_sanction else "해당없음"],
        ["처분 사유", s.reason or "-"],
        ["처분 기간", s.period or "-"],
        ["처분 기관", s.org or "-"],
        ["나라장터 입찰참가자격 제한", "있음" if s.nara_restricted else "없음"],
    ]
    return Table(header=["항목", "내용"], rows=rows, column_widths=[40, 60])


def render_hwpx(draft: CompletionDraft, out_path: str) -> str:
    """완성본 초안을 HWPX로 저장하고 경로를 반환. (HITL 승인 후 호출)"""
    req = draft.req
    children = [
        Heading(1, f"제안서 (검토용 초안) — {req.task_name}"),
        Paragraph("※ 본 산출물은 DB 기반 검토용 초안입니다. 최종 확정·제출 책임은 담당자에게 있습니다."),
        Heading(2, "1. 제안사 일반현황"),
        _general_status(draft),
        Heading(2, "2. 정량 평가 요약 (자기점검)"),
        Paragraph(f"- 참여인력: 총 {len(draft.personnel)}명 중 경력 "
                  f"{req.min_career_months}개월 이상 {draft.career_ge_count}명"),
        Paragraph(f"- 유사 수행실적: 단일 {req.similar_min_amount:,}원 이상 {draft.perf_count}건"),
        Heading(2, "3. 참여인력 총괄 명부 (추천 근거 포함)"),
        _personnel_table(draft),
        Heading(2, "4. 유사 수행실적 (최근 3년, 추천 근거 포함)"),
        _performance_table(draft),
        Heading(2, "5. 제안사 경영상태"),
        _financial_table(draft),
        Heading(2, "6. 회사 일반현황 및 주요연혁"),
        _history_table(draft),
        Heading(2, "7. 부정당업자 제재 현황"),
        _sanction_table(draft),
    ]
    if draft.flags:
        children.append(Heading(2, "8. 검토 플래그 (담당자 확인 필요)"))
        for fl in draft.flags:
            children.append(Paragraph(f"- {fl}"))

    Document(sections=[Section(children=children)]).save_to_path(out_path)
    return out_path
