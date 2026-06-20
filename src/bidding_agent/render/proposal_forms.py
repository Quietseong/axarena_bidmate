"""서식 2-x 구조 일치 렌더러 (Phase 8, Option 3 1차) — CompletionDraft → 완성본 초안 HWPX.

선언적 builder ``Table`` 노드는 표 전체폭을 노출하지 않으므로(기본폭=열수×7200) 하위
``HwpxDocument`` API로 ``add_table(width=TEXT_WIDTH)``를 직접 호출해 모든 표 외곽폭을 고정한다.
타깃은 샘플1 완성본.pdf(서식 2-1~2-6 + 붙임 2종, 정량평가 제출본). 근거 없는 칸은
``[확인 필요]``(생성 금지), 매핑 모호는 ``[해석 주의]``. 출력은 검토용 초안 — 최종 확정은 담당자(HITL).
"""
from hwpx.document import HwpxDocument

from bidding_agent.draft import CompletionDraft

_HWP_PER_MM = 7200 / 25.4
_A4_W, _A4_H = 59528, 84188
_MARGIN = round(20 * _HWP_PER_MM)
TEXT_WIDTH = _A4_W - 2 * _MARGIN
_CONFIRM = "[확인 필요]"
_NOTE = "[해석 주의]"


# ---------------------------------------------------------------- helpers
def _new_doc() -> HwpxDocument:
    doc = HwpxDocument.new()
    doc.set_page_size(width=_A4_W, height=_A4_H, orientation="PORTRAIT")
    doc.set_page_margins(left=_MARGIN, right=_MARGIN, top=_MARGIN, bottom=_MARGIN)
    return doc


def _heading(doc, text, size=16):
    cid = doc.ensure_run_style(bold=True, size=size, font="함초롬바탕")
    doc.add_paragraph(text or "", char_pr_id_ref=cid, inherit_style=False)


def _para(doc, text):
    doc.add_paragraph(text or "", inherit_style=False)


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
        for ci in range(ncol):
            val = row[ci] if ci < len(row) else ""
            t.cell(ri, ci).text = "" if val in (None, "") else str(val)
    if header and shade_header:
        for ci in range(ncol):
            t.set_cell_shading(0, ci, "EAF1FB")
    if weights and len(weights) == ncol:
        t.set_column_widths(weights)
    return t


def _age_from_birth(birth, ref_year: int = 2026):
    s = str(birth or "").strip()
    if len(s) < 4 or not s[:4].isdigit():
        return None
    return ref_year - int(s[:4])


def _birth_of(record) -> str:
    """PersonnelRecord.raw(정규화 헤더명→값)에서 생년월일 값을 찾는다. 없으면 ''."""
    return str(next((v for k, v in record.raw.items() if "생년" in k and v), ""))


def _career_str(months: int) -> str:
    return f"{months // 12}년 {months % 12}개월"


def _all_tables(doc):
    out = []
    for sec in doc.sections:
        for p in sec.paragraphs:
            out.extend(p.tables)
    return out


def _table_count(doc) -> int:
    return len(_all_tables(doc))


def _last_table(doc):
    return _all_tables(doc)[-1]


# ---------------------------------------------------------------- 서식 2-1
def _cover_2_1(doc, draft: CompletionDraft):
    req, c = draft.req, draft.company
    _heading(doc, req.task_name or _CONFIRM, size=20)
    _para(doc, "정량적 평가")
    _table(doc, ["접수번호", "원본/사본"], [["", "□ 원본   □ 사본"]], weights=[50, 50])
    _para(doc, f"업체명: {c.name or _CONFIRM}")


# ---------------------------------------------------------------- 서식 2-2
def _self_eval_2_2(doc, draft: CompletionDraft):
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


# ---------------------------------------------------------------- 서식 2-3
def _general_2_3(doc, draft: CompletionDraft):
    c = draft.company
    _heading(doc, "일반현황 및 주요연혁")
    info = [
        ["회사명", c.name or _CONFIRM],
        ["대표자", c.ceo or _CONFIRM],
        ["사업분야", c.get("주요 업종/사업분야") or _CONFIRM],
        ["주소", c.address or _CONFIRM],
        ["전화번호", c.phone or _CONFIRM],
        ["회사설립년도", c.get("설립일") or _CONFIRM],
        ["해당부문 종사기간", _CONFIRM],
    ]
    _table(doc, ["항목", "내용"], info, weights=[30, 70])
    _heading(doc, "주요 연혁", size=14)
    rows = [[f"{h.year}년", h.content, h.category] for h in draft.history]
    if not rows:
        rows = [[_CONFIRM, _CONFIRM, _CONFIRM]]
    _table(doc, ["연도", "주요연혁", "비고"], rows, weights=[16, 70, 14])


# ---------------------------------------------------------------- 붙임: 인력현황+수행조직
def _org_attach(doc, draft: CompletionDraft):
    flags = []
    _heading(doc, "인력 현황 (제출일 기준)")
    n_exec = sum(1 for sp in draft.personnel
                 if any(k in (sp.record.position or "") for k in ("대표", "이사", "본부장")))
    n_office = len(draft.personnel) - n_exec
    _table(doc, ["구분", "인원(명)", "구분", "인원(명)"],
           [["경영진", n_exec, "사무직", n_office],
            ["기타", _CONFIRM, "계", len(draft.personnel)]],
           weights=[25, 25, 25, 25])
    flags.append(f"{_NOTE} 인력현황은 선택 인력 기준 집계 — 전체 회사 인원은 담당자 확인 필요")

    _heading(doc, "사업 수행조직 및 업무분장 (제출일 기준)")
    pm = draft.pm_candidate
    pm_name = f"{pm.record.name} {pm.record.position}" if pm else _CONFIRM
    _table(doc, ["사업총괄관리자"], [[pm_name]])
    groups = {}
    for sp in draft.personnel:
        if pm is not None and sp is pm:
            continue
        dept = sp.record.dept or "기타"
        groups.setdefault(dept, []).append(f"{sp.record.name} {sp.record.position}")
    if groups:
        depts = list(groups)
        _table(doc, depts, [["\n".join(groups[d]) for d in depts]])
        flags.append(f"{_NOTE} 수행조직 부문 라벨은 DB 소속/부서 기준 — 제안용 부문명은 담당자 조정")
    else:
        _table(doc, ["부문"], [[_CONFIRM]])
    return flags


# ---------------------------------------------------------------- 서식 2-4
def _performance_2_4(doc, draft: CompletionDraft):
    rows = []
    for i, sf in enumerate(draft.performance, start=1):
        r = sf.record
        rows.append([i, r.task_name, f"{r.start}~{r.end}", f"{r.amount:,}", r.client, ""])
    if not rows:
        rows = [["", _CONFIRM, _CONFIRM, _CONFIRM, _CONFIRM, ""]]
    _table(doc, ["연번", "사업명", "사업기간(납품 완료일자)", "계약금액", "발주처", "비고"],
           rows, weights=[8, 34, 20, 16, 16, 6])


def _review_appendix(doc, draft: CompletionDraft):
    _heading(doc, "[검토 부록] 추천 근거 (서식 외)")
    rows = [["실적", sf.record.task_name, sf.rationale or _CONFIRM] for sf in draft.performance]
    rows += [["인력", sp.record.name, sp.rationale or _CONFIRM] for sp in draft.personnel]
    if not rows:
        rows = [[_CONFIRM, _CONFIRM, _CONFIRM]]
    _table(doc, ["구분", "대상", "추천근거"], rows, weights=[12, 30, 58])


# ---------------------------------------------------------------- 서식 2-6
def _roster_2_6(doc, draft: CompletionDraft):
    rows = []
    for idx, sp in enumerate(draft.personnel):
        r = sp.record
        age = _age_from_birth(_birth_of(r))
        rows.append([
            "전담참여" if idx == 0 else "",
            "사업책임자" if sp.is_pm_candidate else (r.dept or _CONFIRM),
            r.name,
            str(age) if age is not None else _CONFIRM,
            r.position,
            r.edu_degree or _CONFIRM,
            r.certs or _CONFIRM,
            _career_str(r.career_total_months),
            _CONFIRM,
        ])
    if not rows:
        rows = [["전담참여"] + [_CONFIRM] * 8]
    _table(doc,
           ["구분", "분야", "성명", "연령", "직위", "최종학력", "자격증",
            "해당분야 근무경력", "참여율(%)"],
           rows, weights=[8, 12, 12, 8, 10, 12, 14, 16, 8])


# ---------------------------------------------------------------- 붙임: 이력사항
def _cv_attach(doc, draft: CompletionDraft):
    people = draft.personnel or []
    for i, sp in enumerate(people):
        r = sp.record
        age = _age_from_birth(_birth_of(r))
        _heading(doc, f"참여인력 이력사항 — {r.name}", size=14)
        _table(doc, ["항목", "내용"], [
            ["성명", r.name],
            ["소속", r.dept or _CONFIRM],
            ["직책", r.position or _CONFIRM],
            ["연령", str(age) if age is not None else _CONFIRM],
            ["해당분야 근무경력", _career_str(r.career_total_months)],
            ["자격증", r.certs or _CONFIRM],
            ["본사업 참여분야", r.duty or _CONFIRM],
            ["본사업 참여기간", _CONFIRM],
            ["본사업 참여율", _CONFIRM],
        ], weights=[30, 70])
        _heading(doc, "주요 경력", size=12)
        _table(doc, ["사업명", "참여기간", "담당업무", "발주처", "비고"],
               [[_CONFIRM, _CONFIRM, _CONFIRM, _CONFIRM, _CONFIRM]],
               weights=[30, 18, 22, 20, 10])
        if i < len(people) - 1:
            _page_break(doc)


# ---------------------------------------------------------------- 조립
def render_proposal_forms(draft: CompletionDraft, out_path: str) -> str:
    """완성본 초안(서식 2-x)을 HWPX로 저장하고 경로를 반환. (HITL 승인 후 호출)"""
    doc = _new_doc()
    _para(doc, "※ 본 산출물은 DB 기반 검토용 초안입니다. 최종 확정·제출 책임은 담당자에게 있습니다.")
    flags = list(draft.flags)
    _cover_2_1(doc, draft)
    _page_break(doc)
    _, f = _self_eval_2_2(doc, draft)
    flags += f
    _page_break(doc)
    _general_2_3(doc, draft)
    _page_break(doc)
    flags += _org_attach(doc, draft)
    _page_break(doc)
    _performance_2_4(doc, draft)
    _page_break(doc)
    _roster_2_6(doc, draft)
    _page_break(doc)
    _cv_attach(doc, draft)
    _page_break(doc)
    _review_appendix(doc, draft)
    if flags:
        _heading(doc, "검토 플래그 (담당자 확인 필요)")
        for fl in flags:
            _para(doc, f"- {fl}")
    doc.save_to_path(out_path)
    return out_path
