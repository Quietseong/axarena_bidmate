"""CompletionDraft → Draft JSON 직렬화 (통합 스펙 2026-06-20-bidmate-integration-design.md).

순수함수(네트워크 X). 프론트 `web/src/data/mockDraft.ts`의 `Draft` 타입과 동일한 형태.
백엔드에 없는 UI 파생 필드(fitScore/summaryNote/badges)는 결정적 규칙으로 생성."""
import datetime
import secrets

from bidding_agent.draft import CompletionDraft

_CAUTION = "[해석 주의]"
_CONFIRM = "[확인 필요]"


def _gen_id() -> str:
    return f"BID-{datetime.datetime.now():%Y%m%d}-{secrets.token_hex(2)}"


def _flag(text: str) -> dict:
    t = (text or "").strip()
    if t.startswith(_CAUTION):
        return {"level": "caution", "text": t[len(_CAUTION):].strip()}
    if t.startswith(_CONFIRM):
        return {"level": "confirm", "text": t[len(_CONFIRM):].strip()}
    return {"level": "confirm", "text": t}


def _num(v):
    """숫자 셀 → int/float, 비었으면 None. 문자열 숫자도 변환."""
    if v in (None, ""):
        return None
    try:
        f = float(v)
        return int(f) if f == int(f) else f
    except (ValueError, TypeError):
        return v


def to_draft_json(draft: CompletionDraft, *, is_fake: bool, session_id: str | None = None) -> dict:
    req = draft.req
    flags = [_flag(f) for f in draft.flags]
    caution_count = sum(1 for f in flags if f["level"] == "caution")
    n = len(draft.personnel)

    fit = round(50 * (draft.career_ge_count / n if n else 0)
                + 50 * (1 if draft.perf_count > 0 else 0)
                - 10 * caution_count)
    fit = max(0, min(100, fit))

    first_caution = next((f for f in flags if f["level"] == "caution"), None)
    if first_caution:
        summary = {"kind": "caution", "text": first_caution["text"]}
    else:
        summary = {"kind": "rationale",
                   "text": f"규칙+LLM 매칭으로 인력 {n}명·유사실적 {draft.perf_count}건을 근거와 함께 추천했습니다."}

    badges = [{"label": "초안 생성됨", "tone": "success"}]
    badges.append({"label": "데모(Fake)", "tone": "neutral"} if is_fake
                  else {"label": "AI 매칭", "tone": "primary"})

    c = draft.company
    fin = draft.financials
    y = max(fin.years) if fin.years else None
    financials = {
        "year": y,
        "revenue": _num(fin.value("매출액", y)) if y else None,
        "netIncome": _num(fin.value("당기순이익", y)) if y else None,
        "equityRatio": _num(fin.value("자기자본비율 (%)", y)) if y else None,
        "currentRatio": _num(fin.value("유동비율 (%)", y)) if y else None,
        "creditRating": fin.credit_rating or None,
    }

    return {
        "session": {"id": session_id or _gen_id(), "taskName": req.task_name, "badges": badges},
        "company": {
            "name": c.name, "ceo": c.ceo, "bizRegNo": c.biz_reg_no,
            "address": c.address, "phone": c.phone, "employees": c.get("직원수 (상근)"),
        },
        "summaryNote": summary,
        "personnel": [{
            "name": sp.record.name, "position": sp.record.position, "dept": sp.record.dept,
            "careerMonths": sp.record.career_total_months, "isPm": sp.is_pm_candidate,
            "rationale": sp.rationale,
        } for sp in draft.personnel],
        "performance": [{
            "taskName": sf.record.task_name, "amount": sf.record.amount,
            "start": sf.record.start, "end": sf.record.end,
            "client": sf.record.client, "rationale": sf.rationale,
        } for sf in draft.performance],
        "financials": financials,
        "history": [{"year": h.year, "month": h.month, "content": h.content, "category": h.category}
                    for h in draft.history],
        "flags": flags,
        "stats": {
            "fitScore": fit, "personnelCount": n, "careerGeCount": draft.career_ge_count,
            "perfCount": draft.perf_count, "minCareerMonths": req.min_career_months,
            "similarMinAmount": req.similar_min_amount,
        },
    }
