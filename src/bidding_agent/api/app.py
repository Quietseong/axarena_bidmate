"""FastAPI 앱 — 업로드/샘플 분석 → Draft JSON, 승인 후 HWPX export (Phase 7 통합).

bidding_agent 파이프라인(extract→requirements→build_completion_draft→서식채움/렌더)을 얇게 감싼다.
LLM 키는 서버 .env에만 둔다. 어댑터는 get_adapter 의존성으로 분리(테스트에서 Fake override)."""
import os
import tempfile
import unicodedata

from fastapi import Depends, FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel

from bidding_agent.config import load_dotenv
from bidding_agent.db.loader import find_db_path
from bidding_agent.models import Requirements
from bidding_agent.orchestrator import build_completion_draft
from bidding_agent.parsing.extract import extract_text
from bidding_agent.parsing.requirements import parse_requirements
from bidding_agent.render.text_renderer import render_draft_text
from bidding_agent.api.serializer import to_draft_json

load_dotenv()  # 서버측 LLM 키 적재

app = FastAPI(title="비드메이트 API")
app.add_middleware(
    CORSMiddleware,
    allow_origins=os.environ.get("BIDMATE_CORS_ORIGINS", "*").split(","),
    allow_methods=["*"], allow_headers=["*"],
)

# 인메모리 세션 저장(로컬/데모). 분석 결과 CompletionDraft를 export 때 재사용.
_SESSIONS: dict[str, object] = {}

_FALLBACK_REQ = Requirements(
    task_name="2026 경북 글로벌 미래모빌리티 포럼 기획 및 운영 용역",
    min_career_months=36, similar_min_amount=25_000_000, similar_window_months=36)


def get_adapter():
    """실 LLM 키 있으면 실제 어댑터, 없으면 Fake(빈 큐). 테스트에서 override."""
    if os.environ.get("OPENROUTER_API_KEY"):
        from bidding_agent.llm.adapter import OpenRouterAdapter
        return OpenRouterAdapter()
    if os.environ.get("ANTHROPIC_API_KEY"):
        from bidding_agent.llm.adapter import ClaudeAdapter
        return ClaudeAdapter()
    from bidding_agent.llm.adapter import FakeLLMAdapter
    return FakeLLMAdapter([])


def _is_fake(adapter) -> bool:
    return adapter.__class__.__name__ == "FakeLLMAdapter"


def _find_sample(basename: str, parent_contains: str = "1") -> str | None:
    # 한글 폴더명은 NFC/NFD 정규화가 어긋날 수 있어 리터럴 글롭이 실패한다 →
    # os.walk로 정규화 비교(대형 트리는 가지치기).
    skip = {"node_modules", ".git", "web", "out", "__pycache__", ".pytest_cache"}
    for root, dirs, files in os.walk("."):
        dirs[:] = [d for d in dirs if d not in skip]
        for f in files:
            if (unicodedata.normalize("NFC", f) == basename
                    and parent_contains in unicodedata.normalize("NFC", os.path.basename(root))):
                return os.path.join(root, f)
    return None


def _sample_requirements() -> Requirements:
    notice, rfp = _find_sample("입찰공고문.pdf"), _find_sample("제안요청서.hwp")
    if notice and rfp:
        try:
            req = parse_requirements(extract_text(notice), extract_text(rfp))
            if req.min_career_months and req.similar_min_amount:
                return req
        except Exception:
            pass
    return _FALLBACK_REQ


def _run(db_path: str, req: Requirements, adapter) -> dict:
    draft = build_completion_draft(db_path, req, adapter)
    data = to_draft_json(draft, is_fake=_is_fake(adapter))
    _SESSIONS[data["session"]["id"]] = draft
    return data


@app.get("/api/health")
def health():
    llm = ("openrouter" if os.environ.get("OPENROUTER_API_KEY")
           else "anthropic" if os.environ.get("ANTHROPIC_API_KEY") else "fake")
    return {"status": "ok", "llm": llm}


@app.post("/api/analyze-sample")
def analyze_sample(adapter=Depends(get_adapter)):
    try:
        db_path = find_db_path(".")
    except ValueError as e:
        raise HTTPException(400, f"샘플 DB를 찾을 수 없습니다: {e}")
    try:
        return _run(db_path, _sample_requirements(), adapter)
    except Exception as e:
        raise HTTPException(500, f"분석 실패: {e}")


@app.post("/api/analyze")
async def analyze(
    notice: UploadFile = File(...),
    rfp: UploadFile = File(...),
    db: UploadFile = File(...),
    forms: UploadFile = File(None),  # noqa: B008 — 선택 서식(레이아웃용, 분석엔 미사용)
    adapter=Depends(get_adapter),
):
    with tempfile.TemporaryDirectory() as tmp:
        paths: dict[str, str] = {}
        for key, uf in (("notice", notice), ("rfp", rfp), ("db", db)):
            dest = os.path.join(tmp, os.path.basename(uf.filename or key))
            with open(dest, "wb") as f:
                f.write(await uf.read())
            paths[key] = dest
        try:
            req = parse_requirements(extract_text(paths["notice"]), extract_text(paths["rfp"]))
        except Exception as e:
            raise HTTPException(400, f"공고/RFP 파싱 실패: {e}")
        try:
            return _run(paths["db"], req, adapter)
        except Exception as e:
            raise HTTPException(500, f"분석 실패: {e}")


class ExportReq(BaseModel):
    session_id: str


@app.post("/api/export")
def export(body: ExportReq):
    draft = _SESSIONS.get(body.session_id)
    if draft is None:
        raise HTTPException(404, "세션을 찾을 수 없습니다. 먼저 분석을 실행하세요.")
    out = os.path.join(tempfile.mkdtemp(), "완성본_초안.hwpx")
    render_draft_text(draft, out)  # 표 없는 평문 초안(웹 미리보기와 동일 내용)
    return FileResponse(out, filename="완성본_초안.hwpx", media_type="application/octet-stream")
