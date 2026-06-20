"""PoC 엔드투엔드 실행: 업로드 문서(공고/RFP/서식) + 과제용 DB → 완성본 초안 HWPX.

흐름: 공고·제안요청서 파싱 → Requirements 자동도출 → DB 매칭+전사 → 초안 → HWPX.
실제 LLM 키(ANTHROPIC_API_KEY)가 있으면 ClaudeAdapter, 없으면 시연용 Fake 팀.
실행: PYTHONPATH=src python examples/run_sample1.py
"""
import glob
import os
import unicodedata

from bidding_agent.config import load_dotenv
from bidding_agent.db.loader import find_db_path
from bidding_agent.models import Requirements
from bidding_agent.parsing.extract import extract_text
from bidding_agent.parsing.requirements import parse_requirements
from bidding_agent.orchestrator import build_completion_draft, render_preview
from bidding_agent.render.forms import render_registration_forms
from bidding_agent.render.text_renderer import render_draft_text

_FALLBACK_REQ = Requirements(
    task_name="2026 경북 글로벌 미래모빌리티 포럼 기획 및 운영 용역",
    min_career_months=36, similar_min_amount=25_000_000, similar_window_months=36,
)


def _find(basename: str, parent_contains: str = "1"):
    for p in glob.glob("**/*", recursive=True):
        if (os.path.isfile(p)
                and unicodedata.normalize("NFC", os.path.basename(p)) == basename
                and parent_contains in unicodedata.normalize("NFC", os.path.basename(os.path.dirname(p)))):
            return p
    return None


def _requirements():
    notice, rfp = _find("입찰공고문.pdf"), _find("제안요청서.hwp")
    if notice and rfp:
        req = parse_requirements(extract_text(notice), extract_text(rfp))
        if req.min_career_months and req.similar_min_amount:
            return req, "문서 파싱 자동도출"
    return _FALLBACK_REQ, "픽스처 fallback"


def _adapter():
    if os.environ.get("OPENROUTER_API_KEY"):
        from bidding_agent.llm.adapter import OpenRouterAdapter
        return OpenRouterAdapter(), False
    if os.environ.get("ANTHROPIC_API_KEY"):
        from bidding_agent.llm.adapter import ClaudeAdapter
        return ClaudeAdapter(), False
    from bidding_agent.llm.adapter import FakeLLMAdapter
    people = ["정해린", "허지수", "권은서", "김정민", "강민지", "조병혁"]
    perfs = ["강서구 청년창업 지원센터 운영 위탁", "1인 창조기업 판로개척 프로그램 운영",
             "초기창업패키지 창업기업 멘토링 운영", "G-콘텐츠 테스트베드 지원사업 운영"]
    return FakeLLMAdapter([
        [{"ref": n, "rationale": "행사 기획·운영 분야 적합"} for n in people],
        [{"ref": t, "rationale": "0.25억 이상 운영·대행 유사실적"} for t in perfs],
    ]), True


def main():
    load_dotenv()  # .env에서 LLM 키 적재(있으면 실제 LLM, 없으면 Fake)
    req, req_src = _requirements()
    adapter, is_fake = _adapter()
    print(f"[요건 출처] {req_src}: 경력 {req.min_career_months}개월↑ / "
          f"유사실적 {req.similar_min_amount:,}원↑ / {req.task_name}")
    draft = build_completion_draft(find_db_path("."), req, adapter)
    print(render_preview(draft))
    os.makedirs("out", exist_ok=True)
    out = os.path.join("out", "완성본_초안_샘플1.hwpx")
    render_draft_text(draft, out)  # 표 없는 평문 초안(복붙용, HITL 승인 후 단계)
    reg = os.path.join("out", "입찰등록서류_초안_샘플1.hwpx")
    render_registration_forms(draft, reg)
    print(f">> 입찰등록서류 생성 완료: {reg}")
    src = "시연용 Fake 팀 — 실제 LLM 선택 아님" if is_fake else "실제 LLM 선택"
    print(f"\n>> HWPX 생성 완료: {out}  ({src})")


if __name__ == "__main__":
    main()
