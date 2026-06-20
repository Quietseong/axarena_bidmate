# 비드메이트(BidMate) 웹앱 디자인 스펙 — Phase 7

> 입찰 행정 서류 자동화 에이전트의 검토용 대시보드 웹앱. 이번 패스는 **디자인(레이아웃·테마·정적 셸)** 확정이 목표이며, 기능 컴포넌트(실 업로드·API 연동·동적 데이터)는 후속 패스에서 붙인다.

- **작성일:** 2026-06-20
- **단계:** Phase 7 (웹앱) — Phase 8(서식 레이아웃 충실도)과 병행, 백엔드/P8와 분리
- **레퍼런스:** `design_ref/` (screen.png, code.html, DESIGN.md) — "Justlegal" 다크 전문 대시보드

## 결정 사항 (brainstorming 확정)

| 항목 | 결정 |
|---|---|
| 스택 | **Expo** (Expo Router + NativeWind/Tailwind), EAS 배포까지 |
| 플랫폼 | **데스크톱 웹 우선** (모바일은 추후, 코드는 유니버설 유지) |
| 범위 | **메인 대시보드 1화면** (분석 프리뷰), 정적/더미 데이터 |
| 테마 | **보라 Obsidian** — `code.html` 토큰 기준(primary `#d0bcff`, 배경 `#0F0F14`/surface `#131318`) |
| 브랜드 | **비드메이트 (BidMate)** · 입찰서류 자동화 |
| 변환 접근법 | **A: 순수 Expo/NativeWind 프리미티브** (`'use dom'` 미사용) |

> 테마 주의: DESIGN.md 산문은 primary `#8B5CF6`로 적혀 있으나 실제 렌더(screen.png)와 code.html 토큰은 `#d0bcff` 계열이다. **스크린샷 충실도를 위해 code.html 토큰을 단일 기준(source of truth)으로 삼는다.**

## 아키텍처 / 프로젝트 구조

Python 백엔드(`src/`)와 분리, Expo 앱은 `web/`:

```
web/
  app/
    _layout.tsx          # Expo Router 루트: 폰트 로드, 전역 배경/테마
    index.tsx            # 대시보드 화면 = 셸 조립 (mockDraft 주입)
  components/
    Sidebar.tsx          # 280px 좌측 네비 (브랜드/검색/이력/토글/프로필)
    TopAppBar.tsx        # 72px 헤더 (타이틀/탭/아이콘/HWPX 다운로드)
    DraftPreviewCard.tsx # 좌 8컬럼: 완성본 초안 미리보기(문서 뷰)
    ReviewFlagsCard.tsx  # 우: 검토 플래그 ([해석주의]/[확인필요]/정상)
    MatchStatsCard.tsx   # 우: 매칭 통계 (요건 충족도/인력/실적)
    ApprovalCard.tsx     # 우: HITL 승인 카드 (Upgrade 카드 재활용)
    UploadBar.tsx        # 하단 고정: 업로드 영역 + 하드제약 푸터
  theme/
    tokens.ts            # DESIGN.md/code.html → 색·타이포·스페이싱 토큰
  data/
    mockDraft.ts         # CompletionDraft 형태의 더미 데이터 (교체 seam)
  global.css             # NativeWind 엔트리
  tailwind.config.js     # tokens 주입
  app.json  package.json  tsconfig.json  ...
```

**핵심 설계 의도 — 교체 이음매(seam):** 모든 컴포넌트는 `data/mockDraft.ts`(백엔드 `CompletionDraft`와 동일 형태)에서만 데이터를 읽는다. 후속 패스에서 더미를 실제 API 응답으로 갈아끼우는 것이 "컴포넌트 나중에 추가"의 진입점이다. 컴포넌트는 props로 데이터를 받는 순수 표현 컴포넌트로 유지한다 (DB 내용 하드코딩 금지 — CLAUDE.md 하드제약과 일치).

## 데이터 형태 (mockDraft)

백엔드 `src/bidding_agent`의 `CompletionDraft`/`render_preview` 출력 구조를 미러링:

```ts
type Draft = {
  session: { id: string; taskName: string; statusBadges: Badge[] };
  company: { name: string; ceo: string; bizRegNo: string; address: string; phone: string; employees?: string };
  personnel: { name: string; position: string; dept: string; careerMonths: number; isPm: boolean; rationale: string }[];
  performance: { taskName: string; amount: number; start: string; end: string; client: string; rationale: string }[];
  financials: { year: number; revenue?: number; netIncome?: number; equityRatio?: number; currentRatio?: number; creditRating?: string };
  history: { year: number; month: number; content: string; category: string }[];
  flags: { level: "caution" | "confirm"; text: string }[];   // [해석 주의]/[확인 필요]
  stats: { fitScore: number; personnelCount: number; careerGeCount: number; perfCount: number; minCareerMonths: number; similarMinAmount: number };
};
```

더미 값은 샘플1(2026 경북 글로벌 미래모빌리티 포럼)을 사용한다.

## 화면 레이아웃 & 컴포넌트 (입찰 도메인 re-skin)

screen.png와 거의 1:1, 텍스트/일부 카드만 입찰 도메인으로 치환.

### 사이드바 (280px)
- 브랜드: `gavel` 아이콘 + `비드메이트` / `입찰서류 자동화`
- 검색: "공고·세션 검색" (pill input)
- 이력: 세션 리스트 (활성 항목 = 좌측 보라 바). 예시 항목은 mockDraft에서.
- 푸터: Light/Dark 토글(Dark 활성, 시각용), 담당자 프로필 + 설정

### 탑바 (72px)
- 타이틀 `입찰 워크스페이스`
- 탭 `분석`(활성) / `서식` / `이력`
- 우측: 알림·도움말 아이콘, primary 버튼 **`HWPX 다운로드`**

### 메인 (12컬럼 → flex 에뮬레이트)
- 페이지 헤더: eyebrow `세션 #BID-2026-0142`, 제목 `분석 프리뷰: {taskName}`, 배지 `초안 생성됨`(녹색) + `AI 매칭`(✨)
- **좌 8컬럼 — 완성본 초안 미리보기 카드**: 헤더(타이틀 + zoom/print), 본문은 문서 스타일:
  - 제목 → `1. 제안사 일반현황`
  - **AI 요약 노트**: ref의 purple left-border 박스 재현 = 매칭 근거 또는 `[해석 주의]` 표면화
  - `2. 참여인력` → `3. 유사 수행실적` → "이하 계속" placeholder
- **우 4컬럼 — 카드 3개**:
  - **검토 플래그 카드**: `[해석 주의]` N(빨강) / `[확인 필요]` N(노랑) / 정상 슬롯 N(녹색) + "전체 플래그 보기"
  - **매칭 통계 카드**: 요건 충족도 게이지 + 2그리드(`참여인력 N명`(경력충족) / `수행실적 N건`)
  - **승인 카드** (Upgrade 프로모 카드 재활용): "담당자 검토가 필요합니다 — 초안 확인 후 승인" + **`초안 승인`** 버튼 → HITL(추천 후 1회) 요구를 화면에 표면화
- **하단 고정 업로드바**: "새 공고 분석을 시작할까요? 입찰공고문·제안요청서·서식·내부 DB(xlsx)를 올리세요." + `첨부`/`문서 업로드`. 푸터 문구 = 하드제약 반영: **"비드메이트 · 검토용 초안 — 최종 확정·제출 책임은 담당자에게 있습니다."**

## 테마 토큰

`code.html`의 `tailwind.config` 토큰 세트를 NativeWind 테마로 그대로 이식:
- 색: surface 계열(#131318 ~ #35343a), bg #0F0F14, primary #d0bcff, on-primary #3c0091, secondary/tertiary/error 등
- 타이포: **Hanken Grotesk**(headline/body) + **Geist**(label/code), `@expo-google-fonts`로 로드
- 라운드/스페이싱: ref 값(rounded, sidebar-width 280px, header-height 72px 등)

## Expo 변환 매핑 (웹 CSS → RN/NativeWind)

| ref (웹) | Expo/RN-web 처리 |
|---|---|
| CSS grid `grid-cols-12` | flex + `flex-[8]`/`flex-[4]` (또는 width %) |
| Material Symbols 폰트 아이콘 | `@expo/vector-icons` MaterialIcons (gavel/description/history/search/notifications/help/download/zoom-in/print/auto-awesome/priority-high/report-problem/check-circle/light-mode/dark-mode/settings/attach-file/upload-file/workspace-premium/more-vert) |
| `position: sticky`/`fixed` | 데스크톱 웹: sticky 헤더/하단바는 RN-web에서 position 스타일 또는 레이아웃으로 처리 |
| `backdrop-blur` (업로드바) | 웹 타겟에서 근사(반투명 배경) — 필수 아님, 미지원 시 단색 근사 |
| custom-scrollbar | 웹 전용 CSS로 근사(선택) |
| hover/transition | 웹 타겟 hover 스타일/Pressable 상태 |

## 배포 (EAS, "배포까지")

- 웹 빌드: `npx expo export -p web`
- 배포: **EAS Hosting** (`eas deploy`), 프로젝트 연결(`eas init`)·`eas.json` 포함
- 실행(개발): 루트가 아니라 `cd web && npx expo start --web`

## 검증

이번 패스는 "컴포넌트 나중에"이므로 검증은 **시각 충실도 중심**:
1. `cd web && npx expo start --web` — 정상 기동
2. TypeScript 타입체크 통과, 콘솔 에러 없음
3. screen.png와 대조: 레이아웃(사이드바/그리드)·색·타이포·간격 일치
4. (선택) 스크린샷 비교(visual-verdict)

기능 테스트(업로드/승인/다운로드 동작)는 후속 컴포넌트 패스에서.

## 범위 밖 (이번 패스 NON-GOALS)

- 실제 파일 업로드·파싱·LLM 연동 (백엔드 wiring)
- HITL 승인 실제 동작/상태 전이
- 다중 화면/라우팅 (업로드/처리중/이력 화면)
- 모바일 반응형 레이아웃
- 인증/세션/저장
```
