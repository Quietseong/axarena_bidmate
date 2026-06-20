"""공고/제안요청서 텍스트 → Requirements 추출 (Phase 5).

규칙(정규식) 기반 1차 추출 — 한국 입찰문서의 표준 정량요건 표현을 노린다.
LLM 기반 추출(견고화)은 후속(키 필요); 본 모듈은 키 없이 결정적으로 검증 가능한 baseline.
값을 못 찾으면 0/""로 두어 호출부가 [확인 필요]로 노출하게 한다(추정 금지)."""
import re

from bidding_agent.models import Requirements


def _ws(text: str) -> str:
    return re.sub(r"\s+", " ", text or "")


def _task_name(text: str) -> str:
    m = re.search(r"용\s*역\s*명\s*[:：]\s*(.+?)\s*(?:❍|○|사업\s*기간|용역\s*기간|$)", text)
    return m.group(1).strip() if m else ""


def parse_requirements(notice_text: str = "", rfp_text: str = "") -> Requirements:
    combined = _ws(notice_text) + " \n " + _ws(rfp_text)
    task = _task_name(_ws(rfp_text)) or _task_name(_ws(notice_text))
    career = re.search(r"경력[이가]?\s*(\d+)\s*년\s*이상", combined)
    amount = re.search(r"(\d+(?:\.\d+)?)\s*억\s*원?\s*이상", combined)  # 0.25억원 이상 → 25,000,000
    window = re.search(r"최근\s*(\d+)\s*년", combined)
    return Requirements(
        task_name=task,
        min_career_months=int(career.group(1)) * 12 if career else 0,
        similar_min_amount=int(float(amount.group(1)) * 100_000_000) if amount else 0,
        similar_window_months=int(window.group(1)) * 12 if window else 0,
    )
