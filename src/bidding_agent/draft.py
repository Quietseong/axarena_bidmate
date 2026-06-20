"""완성본 초안 데이터 모델 — 매칭(인력·실적) + 전사 슬롯의 집계 (ADR-0008).
오케스트레이터가 채우고, HITL 승인 후 렌더러가 HWPX로 출력한다."""
from dataclasses import dataclass, field

from bidding_agent.models import PersonnelRecord, PerformanceRecord, Requirements
from bidding_agent.slots import (
    CompanyInfo, HistoryItem, FinancialStatus, Agent, SanctionStatus,
)


@dataclass
class SelectedPersonnel:
    record: PersonnelRecord
    rationale: str
    is_pm_candidate: bool = False


@dataclass
class SelectedPerformance:
    record: PerformanceRecord
    rationale: str


@dataclass
class CompletionDraft:
    req: Requirements
    company: CompanyInfo
    history: list[HistoryItem]
    financials: FinancialStatus
    agents: list[Agent]
    sanctions: SanctionStatus
    personnel: list[SelectedPersonnel]
    performance: list[SelectedPerformance]
    career_ge_count: int          # 선택 인력 중 경력 요건 충족 수
    perf_count: int               # 선택 수행실적 수
    flags: list[str] = field(default_factory=list)  # [확인 필요]/[해석 주의] 모음

    @property
    def pm_candidate(self) -> SelectedPersonnel | None:
        return next((p for p in self.personnel if p.is_pm_candidate), None)
