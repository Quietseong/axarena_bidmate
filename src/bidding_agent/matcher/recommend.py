from bidding_agent.models import Recommendation, Requirements
from bidding_agent.matcher.rules import filter_personnel, filter_performance
from bidding_agent.llm.adapter import LLMAdapter


def build_personnel_prompt(candidates, req: Requirements) -> str:
    lines = [f"- {p.name} ({p.position}, {p.dept}, 경력 {p.career_total_months}개월, 담당 {p.duty})"
             for p in candidates]
    return (
        f"공고: {req.task_name}\n"
        f"요건: 본 사업 수행분야(행사·포럼·기획·운영·홍보 등)의 업무경력 "
        f"{req.min_career_months}개월 이상 경력자를 우대한다. 사업총괄과 기획·운영 핵심 인력 위주로 "
        "6~8명 내외의 팀을 구성하라.\n"
        "주의: 대표이사 및 총무·회계·인사 등 직접 수행과 무관한 지원인력은 제외하고, "
        "본 사업 적합성이 분명한 인력만 선택한다.\n"
        "아래 후보 중 선정한 인력에 각자 1~2줄 근거를 달아라.\n"
        + "\n".join(lines)
        + '\n선택된 인력만 JSON 배열 [{"ref": 성명, "rationale": 근거}] 로 응답.'
    )


def build_performance_prompt(candidates, req: Requirements) -> str:
    lines = [f"- {p.task_name} ({p.amount:,}원, {p.start}~{p.end}, 분야:{p.category}, 키워드:{p.keywords})"
             for p in candidates]
    return (
        f"공고: {req.task_name}\n"
        f"요건: 최근 3년 내 단일행사 {req.similar_min_amount:,}원 이상의, 본 공고와 성격이 유사한 "
        "행사·포럼·축제 등 기획·운영 실적.\n"
        "아래 후보 중 본 공고와 유사한 실적만 선택하고(유사하지 않으면 선택하지 말 것), "
        "각자 1~2줄로 유사점을 근거로 달아라.\n"
        + "\n".join(lines)
        + '\n선택된 실적만 JSON 배열 [{"ref": 사업명, "rationale": 근거}] 로 응답(없으면 []).'
    )


def _pick_pm(people):
    # PM 후보: (호출부에서 넘긴) 선택된 팀 중 팀장/본부장에서 경력 최대. '대표이사'의 "이사"
    # 오매칭을 막기 위해 토큰을 팀장/본부장으로 한정하고 '대표'는 제외. 적격자가 없으면 None →
    # 오케스트레이터가 'PM 미지정' 플래그로 담당자에게 위임. 자동확정 아님 — HITL 승인 대상.
    senior = [p for p in people
              if "대표" not in p.position and any(t in p.position for t in ("팀장", "본부장"))]
    return max(senior, key=lambda p: p.career_total_months) if senior else None


def recommend(people, perfs, req: Requirements, llm: LLMAdapter) -> dict:
    """규칙 필터(정량) ∩ LLM 선택(유사도)을 교집합해 '부분집합'을 선택한다.
    인력은 전체를 후보로(역할 충족 위주), 실적은 금액 규칙 통과분만 후보로 LLM에 제시.
    호출 순서 고정: 인력 → 실적 (FakeLLMAdapter 큐 순서와 일치).
    주의: 업로드된 DB를 사실 원천으로 한다 — DB에 없는 ref는 생성 금지로 배제."""
    qualified = {p.name for p in filter_personnel(people, req)}  # 경력 요건 충족(근거용)
    name_to_person = {p.name: p for p in people}

    picked_personnel = llm.rank_with_rationale(build_personnel_prompt(people, req))
    # DB에 없는 이름은 생성 금지로 배제. 선택된 팀에서만 PM 후보를 뽑는다.
    selected = [(d, name_to_person[d["ref"]]) for d in picked_personnel
                if d.get("ref") in name_to_person]
    pm = _pick_pm([rec for _, rec in selected])

    qual_perf = {p.task_name for p in filter_performance(perfs, req)}
    perf_candidates = [p for p in perfs if p.task_name in qual_perf]
    picked_perf = llm.rank_with_rationale(build_performance_prompt(perf_candidates, req))

    personnel = []
    for d, rec in selected:
        note = "" if rec.name in qualified else " [경력 3년 미만 참고]"
        rationale = (d.get("rationale", "") + note).strip() or "[근거 필요]"  # 근거 필수 보장
        personnel.append(Recommendation(
            kind="personnel", ref=rec.name, rationale=rationale,
            is_pm_candidate=(pm is not None and rec is pm),
        ))

    performance = []
    for d in picked_perf:
        ref = d.get("ref")
        if ref not in qual_perf:                # 규칙필터 미통과 LLM 선택은 배제(교집합)
            continue
        performance.append(Recommendation(
            kind="performance", ref=ref,
            rationale=d.get("rationale", "").strip() or "[근거 필요]"))

    return {"personnel": personnel, "performance": performance}
