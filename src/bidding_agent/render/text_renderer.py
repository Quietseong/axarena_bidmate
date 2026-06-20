"""완성본 초안 텍스트 렌더러 — CompletionDraft → 표 없는 평문 HWPX (웹 미리보기와 동일 내용).

서식 표 재현(셀 정렬 문제) 대신, `render_preview`의 섹션(일반현황·참여인력·실적·경영상태·연혁·
검토 플래그)을 HWPX 제목/문단으로 그대로 옮긴다. 담당자가 한글 서식에 값을 복사하기 쉬운
깔끔한 검토 초안. 단일 출처(render_preview) 재사용 — 웹 미리보기와 내용이 어긋나지 않는다."""
from bidding_agent.draft import CompletionDraft
from bidding_agent.orchestrator import render_preview
from bidding_agent.render.proposal_forms import _heading, _new_doc, _para


def render_draft_text(draft: CompletionDraft, out_path: str) -> str:
    """완성본 초안을 표 없는 평문 HWPX로 저장하고 경로 반환. (HITL 검토용 초안)"""
    doc = _new_doc()
    for line in render_preview(draft).split("\n"):
        s = line.strip()
        if not s:
            continue
        if s.startswith("## "):
            _heading(doc, s[3:], size=14)
        elif s.startswith("# "):
            _heading(doc, s[2:], size=18)
        elif s.startswith("- "):
            _para(doc, f"· {s[2:]}")
        elif s.startswith("> "):
            _para(doc, s[2:])
        else:
            _para(doc, s)
    doc.save_to_path(out_path)
    return out_path
