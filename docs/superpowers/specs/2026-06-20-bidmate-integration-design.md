# 비드메이트 통합 스펙 — 실데이터 연결 (FastAPI ↔ Expo, 로컬 우선)

> 목업(`web/src/data/mockDraft.ts`) → **실제 bidding_agent 분석 결과**로 교체. 로컬에서 end-to-end 동작 + 테스트가 목표. 배포는 추후(단일 FastAPI가 web/dist 서빙 형태로 전환 가능).

- **작성일:** 2026-06-20 · **단계:** Phase 7 통합 · **선행:** 디자인 스펙 `2026-06-20-bidmate-webapp-design.md`
- **결정(brainstorming):** 토폴로지=**로컬 우선**(FastAPI :8000 + Expo dev :8081), 업로드 UX=**실 업로드 + "샘플1으로 시도" 병행**.

## 아키텍처

```
[브라우저] Expo 웹(:8081) ──fetch(dev CORS)──> [FastAPI :8000] ──> bidding_agent ──> OpenRouter(.env, 서버측)
```
- LLM 키는 **서버에만**. FastAPI는 bidding_agent 위 **얇은 레이어**(핵심 로직 재사용, 중복 0).
- 키 있으면 실 LLM(OpenRouterAdapter), 없으면 Fake 폴백. 샘플 경로는 키 없을 때 Fake를 샘플 정답으로 시드.

## 백엔드 (`src/bidding_agent/api/`)

- `serializer.py` — `to_draft_json(draft: CompletionDraft, *, is_fake: bool) -> dict`. 순수함수(네트워크X), 단위테스트 대상.
- `app.py` — FastAPI 앱 + 라우트 + CORS + 인메모리 세션 저장({session_id: CompletionDraft}).
- 의존성 추가(pyproject): `fastapi`, `uvicorn[standard]`, `python-multipart`. 실행: `uvicorn bidding_agent.api.app:app --reload`.
- 어댑터는 의존성 주입(`get_adapter`)으로 분리 → 테스트에서 Fake로 override.

### 엔드포인트
| 메서드 | 경로 | 입력 | 출력 |
|---|---|---|---|
| GET | `/api/health` | — | `{status:"ok", llm:"openrouter"|"fake"}` |
| POST | `/api/analyze` | multipart: `notice`(PDF), `rfp`(HWP/HWPX), `db`(xlsx), `forms`(PDF,선택) | `Draft` JSON |
| POST | `/api/analyze-sample` | — | `Draft` JSON (리포 번들 샘플1 파일 사용) |
| POST | `/api/export` | `{session_id}` | HWPX 파일(`완성본_초안.hwpx`, attachment) |

- analyze: 업로드 임시저장 → `extract_text(notice/rfp)` → `parse_requirements` → `build_completion_draft(db, req, adapter)` → 직렬화. session_id 발급·draft 저장.
- export: session_id로 저장된 CompletionDraft 조회 → `render_hwpx` → 파일 응답. (없으면 404)
- 에러: 파싱/입력 오류 400, LLM/내부 오류 500, 본문 `{error: str}`. 프론트가 error 상태로 표시.

## 데이터 계약 (`CompletionDraft` → `Draft` JSON)

`Draft` 타입은 현 `mockDraft.ts`와 동일. 매핑:
- `session` = `{id: "BID-<날짜>-<seq>", taskName: req.task_name, badges}`
- `company` = `{name, ceo, bizRegNo:biz_reg_no, address, phone, employees: get("직원수 (상근)")}`
- `personnel[]` = `{name, position, dept, careerMonths: career_total_months, isPm: is_pm_candidate, rationale}`
- `performance[]` = `{taskName: task_name, amount, start, end, client, rationale}`
- `financials` = 최신연도 y=max(years): `{year:y, revenue: value("매출액",y), netIncome: value("당기순이익",y), equityRatio: value("자기자본비율 (%)",y), currentRatio: value("유동비율 (%)",y), creditRating: credit_rating}`. years 없으면 null들.
- `history[]` = `{year, month, content, category}`
- `flags[]` = 문자열 파싱: `[해석 주의]`→`{level:"caution", text}`, `[확인 필요]`→`{level:"confirm", text}` (마커 제거한 나머지가 text)
- `stats` = `{personnelCount: len(personnel), careerGeCount: career_ge_count, perfCount: perf_count, minCareerMonths: req.min_career_months, similarMinAmount: req.similar_min_amount, fitScore}`

### 파생 필드 (백엔드에 직접 없음 — 결정적 규칙)
- `fitScore` (0~100): `round(50*(career_ge_count/len(personnel) if personnel else 0) + 50*(1 if perf_count>0 else 0) - 10*caution수)`, clamp 0~100.
- `summaryNote`: caution 플래그 있으면 `{kind:"caution", text:첫 caution}`; 없으면 `{kind:"rationale", text:f"규칙+LLM 매칭으로 인력 N명·유사실적 M건을 근거와 함께 추천"}`.
- `badges`: `[{label:"초안 생성됨", tone:"success"}]` + (`is_fake` ? `{label:"데모(Fake)", tone:"neutral"}` : `{label:"AI 매칭", tone:"primary"}`).

## 프론트 (`web/`)

- `src/data/api.ts` — `BASE = process.env.EXPO_PUBLIC_API_URL ?? "http://localhost:8000"`. 함수: `health()`, `analyze(files)`, `analyzeSample()`, `exportHwpx(sessionId)`(blob→다운로드).
- `src/app/index.tsx` — 정적 mockDraft 주입 제거 → 상태머신 `idle | analyzing | ready | error`. draft/sessionId/approved 상태 보유. 핸들러를 자식에 props로 전달.
  - idle: 빈 안내(업로드 유도), analyzing: 처리중 오버레이, ready: 실 Draft 카드, error: 메시지+재시도.
- `UploadBar` — props `{onUpload(files), onSample(), loading}`. "문서 업로드"=웹 파일 피커(다중선택, 확장자 분류: xlsx→db, hwp/hwpx→rfp, pdf 1번째→notice·2번째→forms), "샘플1으로 시도" 버튼 추가.
- `TopAppBar` — props `{onDownload, downloadEnabled}`. HWPX 다운로드 → `exportHwpx`.
- `ApprovalCard` — props `{onApprove, approved}`. 승인 전 다운로드 비활성(HITL 게이트).
- `StatusBadge`(index 내) — `tone:"neutral"` 처리 추가.
- `mockDraft.ts` — `Draft` 타입 정의 + 테스트 픽스처로 유지(정적 주입만 제거).
- 파일 피커: `expo-document-picker`(웹 지원). FormData 구성해 fetch.

## 테스트 (TDD)

- **백엔드(우선, pytest)**:
  - `tests/test_serializer.py` — 구성한 CompletionDraft → Draft JSON 키/값, flag level 파싱, fitScore 공식, summaryNote/badges.
  - `tests/test_api.py` — FastAPI TestClient + 어댑터 Fake override + 샘플 픽스처: `/api/health`, `/api/analyze-sample`(200·인력≥1·유효 Draft), `/api/export`(200·`PK` zip 헤더), 잘못된 session_id(404).
  - 기존 46테스트 회귀 없음.
- **프론트**: `tsc --noEmit` 클린 + E2E 스크린샷(아래). (Expo 테스트러너 미설정 — 별도 도입 안 함.)
- **E2E**: uvicorn 기동 → Expo 웹에서 "샘플1으로 시도" → 실 Draft 렌더 스크린샷 대조.

## 실행 (배포 추후)
- ① `PYTHONPATH=src uvicorn bidding_agent.api.app:app --reload --port 8000`
- ② `cd web && npx expo start --web`

## 범위 밖
- 클라우드 배포(추후 단일 FastAPI 서빙으로 전환), 인증/멀티세션 영속화(인메모리만), 서약/위임 폼 export(완성본 HWPX만), 모바일 반응형, 실시간 진행률 스트리밍.
