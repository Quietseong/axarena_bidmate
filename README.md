# 비드메이트 (BidMate) — 입찰 행정 서류 자동화 에이전트

입찰 **공고문/RFP**와 회사 **내부 DB(xlsx)**를 입력받아, 공고 조건에 맞는 **실적·인력을 선택**하고
기관별 제출 서식에 매핑한 **검토용 초안(HWPX)**을 생성하는 에이전트입니다.

> 핵심 원칙: 빠른 작성이 아니라 **"무엇을 넣을지 판단하고 근거를 남기는 것"**.
> 모든 산출물은 **검토용 초안**이며, 최종 확정·제출 책임은 항상 담당자(사람)에게 있습니다 — **human-in-the-loop**.

---

## 무엇을 하나

- **문서 파싱** — 공고문(PDF)·제안요청서(HWP/HWPX)에서 정량 요건(경력·유사실적 기준 등)을 자동 도출
- **매칭(규칙 + LLM)** — 규칙 필터 ∩ LLM 근거로 참여인력·유사실적을 선택하고 **추천 근거**를 첨부.
  DB에 없는 값은 **지어내지 않고** `[확인 필요]`로 표시
- **전사** — 회사정보·연혁·재무·대리인·제재이력을 DB 사실 그대로 옮김
- **검토 플래그** — `[확인 필요]`(누락) / `[해석 주의]`(모호·위험) 자동 표면화
- **HWPX 생성** — 완성본 초안 + 업로드 서식(PDF) 자동 추출·채움(표 격자 → HWPX 재조립)
- **웹앱** — 업로드 → 분석 프리뷰 → **담당자 승인(HITL)** → HWPX 다운로드

---

## 아키텍처

```
┌─────────────────────────┐      fetch       ┌──────────────────────────────┐
│  프론트엔드 (web/)        │ ───────────────▶ │  백엔드 FastAPI (src/.../api) │
│  Expo + Expo Router      │                  │  /api/analyze · analyze-sample│
│  NativeWind(Tailwind)    │ ◀─── Draft JSON ─│  /api/export(HWPX) · /health  │
│  데스크톱 웹 대시보드      │                  └───────────────┬──────────────┘
└─────────────────────────┘                                  │ 호출
                                                              ▼
                                        ┌──────────────────────────────────────┐
                                        │  bidding_agent 파이프라인 (Python)      │
                                        │  파싱 → 요건 → 매칭(규칙+LLM) + 전사     │
                                        │  → CompletionDraft → HWPX 렌더/서식채움 │
                                        └───────────────┬──────────────────────┘
                                                        │ (매칭 근거)
                                                        ▼  OpenRouter (LLM, 키는 서버 .env)
```

LLM 키는 **서버에만** 둡니다(브라우저 노출 없음). FastAPI는 `bidding_agent` 위의 얇은 레이어입니다.

---

## 처리 흐름

```
공고(PDF)·RFP(HWP)·DB(xlsx)  →  요건 자동도출  →  규칙 필터 + LLM 근거(인력·실적 선택)
                                                        +  전사(회사/연혁/재무/대리인/제재)
                                                        ↓
                                            CompletionDraft (+ [확인 필요]/[해석 주의] 플래그)
                                                        ↓
                                    ▣ HITL: 담당자가 프리뷰 검토 후 1회 승인
                                                        ↓
                                            완성본 초안 HWPX / 서식 자동 채움 HWPX
```

---

## 프로젝트 구조

```
axarena/
├── src/bidding_agent/          # 핵심 엔진 (Python)
│   ├── models.py  slots.py  draft.py          # 데이터 모델
│   ├── config.py                              # .env 로더
│   ├── db/{loader,transcribe}.py              # DB(xlsx) 로드·전사
│   ├── matcher/{rules,recommend}.py           # 규칙 필터 + LLM 매칭
│   ├── llm/adapter.py                         # LLM 어댑터(OpenRouter/Claude/Fake)
│   ├── parsing/{extract,requirements}.py      # 문서 파싱·요건 추출
│   ├── render/                                # HWPX 생성
│   │   ├── hwpx_renderer.py  proposal_forms.py
│   │   ├── form_filler.py                     # 업로드 서식 PDF → HWPX 자동 채움
│   │   └── forms.py  text_renderer.py
│   └── api/{app,serializer}.py                # FastAPI 웹 API
├── web/                        # 프론트엔드 (Expo, 데스크톱 웹 우선)
│   ├── src/app/                # Expo Router 라우트(_layout, index)
│   ├── src/components/         # Sidebar·TopAppBar·DraftPreviewCard·...·UploadBar
│   ├── src/data/{api.ts,mockDraft.ts}         # API 클라이언트 + Draft 타입
│   └── src/theme · tw · global.css            # NativeWind/테마
├── examples/run_sample1.py     # CLI 엔드투엔드 데모
├── tests/                      # pytest (74 passed, EVAL 제외)
├── docs/                       # ADR·PRD·스펙·계획
└── (과제용) ...DB.xlsx, 공고 및 제출완성본/, 서류서식모음/   # 입력 자료(샘플)
```

---

## 빠른 시작

### 사전 요구
- **Python 3.11+** (개발 환경: 3.13) / **Node 18+** (개발 환경: 24)
- LLM 키: 루트 `.env`에 `OPENROUTER_API_KEY=...` (`.env.example` 참고). 키가 없으면 데모용 Fake로 폴백됩니다.

### 1) 백엔드 (FastAPI) — 터미널 1
```powershell
cd C:\Users\ys\Project\axarena
python -m pip install fastapi "uvicorn[standard]" python-multipart   # 최초 1회
$env:PYTHONPATH = "$PWD\src"; $env:PYTHONUTF8 = "1"
python -m uvicorn bidding_agent.api.app:app --port 8000
```
정상 기동 시: `Application startup complete.` / `Uvicorn running on http://127.0.0.1:8000`.
확인: <http://127.0.0.1:8000/api/health> → `{"status":"ok","llm":"openrouter"}`

> ⚠ 반드시 **레포 루트**에서 실행하세요(앱이 cwd 기준으로 DB·샘플 파일을 찾습니다).

### 2) 프론트엔드 (Expo 웹) — 터미널 2
```powershell
cd C:\Users\ys\Project\axarena\web
npm install        # 최초 1회 (Windows 설정은 자동 적용 — 아래 참고)
npx expo start --web
```
브라우저가 열리면 하단 **"샘플1으로 시도"** → 분석(실 LLM ~90초) → 실데이터 대시보드 →
**"초안 승인"** → 상단 **"HWPX 다운로드"**.

> Windows 빌드 메모: `web/`는 NativeWind v5 + SDK56 조합을 위해 `.npmrc(legacy-peer-deps)`와
> `patch-package`(react-native-css 경로 버그)를 사용합니다. `npm install` 시 `postinstall`로 자동 적용됩니다.

### CLI만 사용 (웹 없이)
```powershell
$env:PYTHONPATH = "$PWD\src"; python examples/run_sample1.py
# → out/ 에 완성본·서식 채움 HWPX 생성
```

---

## API

| 메서드 | 경로 | 설명 |
|---|---|---|
| `GET`  | `/api/health` | 상태 + LLM 소스(`openrouter`/`anthropic`/`fake`) |
| `POST` | `/api/analyze` | multipart 업로드(공고/RFP/DB/서식) → Draft JSON |
| `POST` | `/api/analyze-sample` | 번들 샘플1 파일로 분석 → Draft JSON |
| `POST` | `/api/export` | `{session_id}` → 완성본/서식 채움 **HWPX 다운로드** |

응답 `Draft` JSON은 `web/src/data/mockDraft.ts`의 타입과 동일하며, 백엔드 `CompletionDraft`를
`api/serializer.py`가 변환합니다(파생 필드: `fitScore`/`summaryNote`/`badges`).

---

## 테스트

```powershell
$env:PYTHONUTF8 = "1"; python -m pytest --ignore=tests/test_eval_sample1.py -q   # 74 passed
cd web; npx tsc --noEmit                                                          # 프론트 타입체크
```
- 백엔드: 매칭·전사·오케스트레이션·파싱·렌더·서식채움 + API/직렬화기(`test_api`·`test_serializer`) 단위/통합 테스트
- `tests/test_eval_sample1.py`는 **실 LLM EVAL**(OpenRouter 키 필요)이라 기본 실행에서 제외
- 프론트는 `tsc` 클린 + 실 LLM E2E(샘플 분석 → 실데이터 렌더) 수동 검증 완료

---

## 핵심 설계 결정 · 하드 제약

- **DB(xlsx)는 런타임 업로드 입력** — 제공된 과제용 DB는 그 샘플. 코드는 DB 내용을 하드코딩하지 않고
  경로·헤더명 기반으로 동작 (ADR-0008)
- **생성 금지** — DB에 없는 값은 만들지 않고 `[확인 필요]`로 노출
- **근거 필수** — 모든 추천에 공고 조건과 매칭한 근거를 첨부
- **HITL** — 출력은 항상 검토용 초안. 담당자 승인 단계를 건너뛰지 않음
- **제출물은 HWPX**, 출력 언어·표기는 한국어
- 자세한 결정 근거: `docs/adr/`, `docs/PRD.md`, `CONTEXT.md`

---

## 현재 상태 · 한계 · 로드맵

**완료**
- 매칭 + 전사 + 오케스트레이션 + 문서 파싱 + 실 LLM(OpenRouter)
- HWPX 완성본 / 서식 2-x 구조일치 / 업로드 서식 자동 채움
- 웹앱 디자인 + **실데이터 통합(로컬 end-to-end)** — 업로드→분석→HITL 승인→HWPX 다운로드

**한계 / 후속**
- 실 LLM 매칭이 **~90초** 소요(분석 중 표시) — 모델/병렬화로 개선 여지
- **로컬 전용**(미배포) — 배포 시 권장 구성: 단일 FastAPI가 `web/dist`까지 서빙
- 추가 화면(업로드/처리중/이력 라우팅), 모바일 반응형 미구현
- 샘플1 중심 — 샘플2~5 일반화 및 서식 정밀화 진행 예정

---

> 본 저장소의 모든 산출물은 **검토용 초안**입니다. 최종 확정·제출 책임은 담당자에게 있습니다.
