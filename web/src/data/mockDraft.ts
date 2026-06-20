/**
 * 목업 데이터 — 백엔드 `CompletionDraft`(src/bidding_agent) 형태를 미러링한다.
 * 디자인 패스용 정적 더미이며, 후속 패스에서 이 객체를 실제 API 응답으로 교체한다(교체 seam).
 * 값은 샘플1(2026 경북 글로벌 미래모빌리티 포럼) 기준의 가공된 예시이다 — 실제 DB 내용이 아니다.
 */

export type Badge = { label: string; tone: "neutral" | "primary" | "success" };

export type Draft = {
  session: { id: string; taskName: string; badges: Badge[] };
  company: {
    name: string;
    ceo: string;
    bizRegNo: string;
    address: string;
    phone: string;
    employees: string;
  };
  summaryNote: { kind: "rationale" | "caution"; text: string };
  personnel: {
    name: string;
    position: string;
    dept: string;
    careerMonths: number;
    isPm: boolean;
    rationale: string;
  }[];
  performance: {
    taskName: string;
    amount: number;
    start: string;
    end: string;
    client: string;
    rationale: string;
  }[];
  financials: {
    year: number;
    revenue: number;
    netIncome: number;
    equityRatio: number;
    currentRatio: number;
    creditRating: string;
  };
  history: { year: number; month: number; content: string; category: string }[];
  flags: { level: "caution" | "confirm"; text: string }[];
  stats: {
    fitScore: number;
    personnelCount: number;
    careerGeCount: number;
    perfCount: number;
    minCareerMonths: number;
    similarMinAmount: number;
  };
};

export const mockDraft: Draft = {
  session: {
    id: "BID-2026-0142",
    taskName: "2026 경북 글로벌 미래모빌리티 포럼 기획 및 운영 용역",
    badges: [
      { label: "초안 생성됨", tone: "success" },
      { label: "AI 매칭", tone: "primary" },
    ],
  },
  company: {
    name: "(주)인트윈",
    ceo: "정○○",
    bizRegNo: "123-86-45678",
    address: "서울특별시 강서구 마곡중앙로 ○○",
    phone: "02-000-0000",
    employees: "48",
  },
  summaryNote: {
    kind: "caution",
    text: "과제용 DB에 행사·포럼 분야 직접 실적이 없어, 운영·대행 유사실적으로 대체 추천했습니다. 적합성은 담당자 확인이 필요합니다.",
  },
  personnel: [
    { name: "정해린", position: "수석", dept: "사업운영본부", careerMonths: 152, isPm: true, rationale: "행사 기획·운영 총괄 경험, 경력 36개월 충족" },
    { name: "허지수", position: "책임", dept: "사업운영본부", careerMonths: 98, isPm: false, rationale: "지원사업 운영 다수, 현장 관리 적합" },
    { name: "권은서", position: "선임", dept: "콘텐츠기획팀", careerMonths: 74, isPm: false, rationale: "콘텐츠·프로그램 기획 분야 적합" },
    { name: "김정민", position: "선임", dept: "사업운영본부", careerMonths: 61, isPm: false, rationale: "운영 대행 실무, 정산·보고 경험" },
    { name: "강민지", position: "전임", dept: "콘텐츠기획팀", careerMonths: 40, isPm: false, rationale: "홍보·섭외 지원, 경력 36개월 충족" },
    { name: "조병혁", position: "전임", dept: "사업운영본부", careerMonths: 28, isPm: false, rationale: "운영 보조 — 경력 36개월 미달(참고)" },
  ],
  performance: [
    { taskName: "강서구 청년창업 지원센터 운영 위탁", amount: 480_000_000, start: "2023-03", end: "2024-02", client: "강서구청", rationale: "0.25억 이상 운영·위탁 유사실적" },
    { taskName: "1인 창조기업 판로개척 프로그램 운영", amount: 120_000_000, start: "2023-05", end: "2023-12", client: "중소벤처기업부", rationale: "프로그램 기획·운영 대행 유사실적" },
    { taskName: "초기창업패키지 창업기업 멘토링 운영", amount: 95_000_000, start: "2024-01", end: "2024-11", client: "창업진흥원", rationale: "다수 참여자 대상 운영 유사실적" },
    { taskName: "G-콘텐츠 테스트베드 지원사업 운영", amount: 60_000_000, start: "2023-04", end: "2023-11", client: "경기콘텐츠진흥원", rationale: "콘텐츠 분야 운영 유사실적" },
  ],
  financials: {
    year: 2025,
    revenue: 5_240_000,
    netIncome: 318_000,
    equityRatio: 42.6,
    currentRatio: 168.4,
    creditRating: "BB+",
  },
  history: [
    { year: 2024, month: 11, content: "초기창업패키지 멘토링 운영 수주", category: "수주" },
    { year: 2023, month: 3, content: "강서구 청년창업 지원센터 운영 위탁 개시", category: "수주" },
    { year: 2021, month: 6, content: "콘텐츠기획팀 신설", category: "조직" },
    { year: 2019, month: 4, content: "(주)인트윈 법인 설립", category: "설립" },
  ],
  flags: [
    { level: "caution", text: "행사·포럼 직접 실적 0건 — 유사실적 대체, 적합성 담당자 확인" },
    { level: "confirm", text: "총괄책임자(PM) 후보 1인 — 담당자 최종 지정 필요" },
    { level: "confirm", text: "재무 신용등급 확인 필요 — 최신 평가서 첨부" },
  ],
  stats: {
    fitScore: 92,
    personnelCount: 6,
    careerGeCount: 5,
    perfCount: 4,
    minCareerMonths: 36,
    similarMinAmount: 25_000_000,
  },
};
