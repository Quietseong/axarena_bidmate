"""FastAPI 통합테스트 (TDD) — analyze-sample / export / health.
어댑터는 Fake로 override(네트워크 X). 샘플 픽스처(리포 번들 샘플1 + 과제용 DB) 사용."""
import pytest
from fastapi.testclient import TestClient

from bidding_agent.llm.adapter import FakeLLMAdapter
from bidding_agent.api.app import app, get_adapter

_PEOPLE = ["정해린", "허지수", "권은서", "김정민", "강민지", "조병혁"]
_PERFS = ["강서구 청년창업 지원센터 운영 위탁", "1인 창조기업 판로개척 프로그램 운영",
          "초기창업패키지 창업기업 멘토링 운영", "G-콘텐츠 테스트베드 지원사업 운영"]


def _fake_adapter():
    return FakeLLMAdapter([
        [{"ref": n, "rationale": "행사 기획·운영 적합"} for n in _PEOPLE],
        [{"ref": t, "rationale": "0.25억 이상 운영·대행 유사실적"} for t in _PERFS],
    ])


@pytest.fixture
def client():
    app.dependency_overrides[get_adapter] = _fake_adapter
    c = TestClient(app)
    yield c
    app.dependency_overrides.clear()


def test_health(client):
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_analyze_sample_returns_valid_draft(client):
    r = client.post("/api/analyze-sample")
    assert r.status_code == 200, r.text
    d = r.json()
    # Draft 계약의 핵심 키
    for k in ("session", "company", "personnel", "performance", "flags", "stats"):
        assert k in d, k
    assert d["session"]["taskName"]
    assert isinstance(d["personnel"], list)
    assert d["stats"]["minCareerMonths"] > 0
    # Fake가 정상 매칭되면 인력 1명 이상
    assert len(d["personnel"]) >= 1


def test_export_roundtrip(client):
    sid = client.post("/api/analyze-sample").json()["session"]["id"]
    e = client.post("/api/export", json={"session_id": sid})
    assert e.status_code == 200, e.text
    assert e.content[:2] == b"PK"  # HWPX = zip
    assert "attachment" in e.headers.get("content-disposition", "").lower()


def test_export_unknown_session_404(client):
    e = client.post("/api/export", json={"session_id": "does-not-exist"})
    assert e.status_code == 404


def test_export_returns_text_draft(client, tmp_path):
    # export는 표 없는 평문 초안(render_draft_text)을 반환한다.
    sid = client.post("/api/analyze-sample").json()["session"]["id"]
    e = client.post("/api/export", json={"session_id": sid})
    assert e.status_code == 200, e.text
    p = tmp_path / "out.hwpx"
    p.write_bytes(e.content)
    from hwpx.document import HwpxDocument
    text = HwpxDocument.open(str(p)).export_text()
    assert "제안사 일반현황" in text   # 섹션 구조
    assert "㈜인트윈" in text          # 회사정보 채워짐
