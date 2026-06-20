"""오케스트레이터 — 과제용 DB + 공고요건 → 완성본 초안 조립 + HITL 미리보기 (ADR-0001/0005/0008).

흐름: 로드 → 매칭(인력·실적) + 전사(회사·연혁·재무·대리인·제재) → CompletionDraft.
HITL: 이 초안(미리보기)을 담당자가 1회 검토·승인한 뒤 렌더러(HWPX)로 넘긴다.
하드 제약: DB에 없는 값은 만들지 않는다 — 빈 값은 [확인 필요]로 노출."""
from bidding_agent.models import Requirements
from bidding_agent.llm.adapter import LLMAdapter
from bidding_agent.db.loader import load_personnel, load_performance
from bidding_agent.db.transcribe import (
    load_company_info, load_history, load_financials, load_agents, load_sanctions,
)
from bidding_agent.matcher.recommend import recommend
from bidding_agent.draft import (
    CompletionDraft, SelectedPersonnel, SelectedPerformance,
)

_CONFIRM = "[확인 필요]"
_CAUTION = "[해석 주의]"


def build_completion_draft(db_path: str, req: Requirements, llm: LLMAdapter) -> CompletionDraft:
    people = load_personnel(db_path)
    perfs = load_performance(db_path)
    rec = recommend(people, perfs, req, llm)

    p_by_name = {p.name: p for p in people}
    f_by_name = {p.task_name: p for p in perfs}
    personnel = [SelectedPersonnel(p_by_name[r.ref], r.rationale, r.is_pm_candidate)
                 for r in rec["personnel"] if r.ref in p_by_name]
    performance = [SelectedPerformance(f_by_name[r.ref], r.rationale)
                   for r in rec["performance"] if r.ref in f_by_name]
    career_ge = sum(1 for sp in personnel
                    if sp.record.career_total_months >= req.min_career_months)

    company = load_company_info(db_path)
    sanctions = load_sanctions(db_path)
    draft = CompletionDraft(
        req=req, company=company, history=load_history(db_path),
        financials=load_financials(db_path), agents=load_agents(db_path),
        sanctions=sanctions, personnel=personnel, performance=performance,
        career_ge_count=career_ge, perf_count=len(performance),
    )
    draft.flags = _collect_flags(draft)
    return draft


def _collect_flags(d: CompletionDraft) -> list[str]:
    flags: list[str] = []
    for key in ("회사명 (국문)", "사업자등록번호", "대표자명", "주소 (도로명)"):
        if not d.company.get(key):
            flags.append(f"{_CONFIRM} 회사정보 '{key}' 누락")
    if not d.personnel:
        flags.append(f"{_CONFIRM} 선택된 참여인력 없음")
    if not d.performance:
        flags.append(f"{_CONFIRM} 선택된 수행실적 없음")
    if d.personnel and d.pm_candidate is None:
        flags.append(f"{_CONFIRM} 총괄책임자(PM) 후보 미지정 — 담당자 지정 필요")
    if d.sanctions.has_sanction:
        nara = "있음" if d.sanctions.nara_restricted else "없음"
        flags.append(
            f"{_CAUTION} 최근 3년 제재이력 있음(사유: {d.sanctions.reason or '미기재'}; "
            f"나라장터 입찰참가자격 제한 {nara}) — 입찰참가자격 영향 여부 담당자 확인")
    return flags


def render_preview(d: CompletionDraft) -> str:
    """HITL 검토용 텍스트 미리보기(완성본 초안 요약). 승인 전 검토 surface."""
    L: list[str] = []
    L.append(f"# 완성본 초안 (검토용) — {d.req.task_name}")
    L.append("\n## 제안사 일반현황")
    c = d.company
    L.append(f"- 회사명: {c.name or _CONFIRM} ({c.name_en})")
    L.append(f"- 대표자: {c.ceo or _CONFIRM} / 사업자등록번호: {c.biz_reg_no or _CONFIRM}")
    L.append(f"- 주소: {c.address or _CONFIRM}")
    L.append(f"- 대표전화: {c.phone or _CONFIRM} / 상시직원: {c.get('직원수 (상근)') or _CONFIRM}명")

    L.append(f"\n## 참여인력 ({len(d.personnel)}명, 경력 {d.req.min_career_months}개월↑ {d.career_ge_count}명)")
    for sp in d.personnel:
        r = sp.record
        pm = " ★PM후보" if sp.is_pm_candidate else ""
        yrs = f"{r.career_total_months // 12}년 {r.career_total_months % 12}개월"
        L.append(f"- {r.name}{pm} ({r.position}/{r.dept}, 경력 {yrs}) — {sp.rationale}")

    L.append(f"\n## 유사 수행실적 ({len(d.performance)}건, 단일 {d.req.similar_min_amount:,}원↑)")
    for sf in d.performance:
        r = sf.record
        L.append(f"- {r.task_name} ({r.amount:,}원, {r.start}~{r.end}, {r.client}) — {sf.rationale}")

    L.append("\n## 제안사 경영상태 (단위 천원)")
    f = d.financials
    if f.years:
        y = max(f.years)
        L.append(f"- {y}년 매출액: {_num(f.value('매출액', y))} / 당기순이익: {_num(f.value('당기순이익', y))}")
        L.append(f"- 자기자본비율: {_pct(f.value('자기자본비율 (%)', y))} / "
                 f"유동비율: {_pct(f.value('유동비율 (%)', y))} / 신용등급: {f.credit_rating or _CONFIRM}")

    L.append(f"\n## 회사 연혁 ({len(d.history)}건)")
    for h in d.history[:5]:
        L.append(f"- {h.year}.{h.month:02d} {h.content} ({h.category})")
    if len(d.history) > 5:
        L.append(f"- … 외 {len(d.history) - 5}건")

    if d.flags:
        L.append("\n## ⚠ 검토 플래그")
        for fl in d.flags:
            L.append(f"- {fl}")
    L.append("\n> 본 산출물은 검토용 초안입니다. 최종 확정·제출 책임은 담당자에게 있습니다.")
    return "\n".join(L)


def _num(v) -> str:
    try:
        return f"{int(float(v)):,}" if v not in (None, "") else _CONFIRM
    except (ValueError, TypeError):
        return str(v)


def _pct(v) -> str:
    try:
        return f"{float(v):.1f}%" if v not in (None, "") else _CONFIRM
    except (ValueError, TypeError):
        return str(v)
