from bidding_agent.models import PersonnelRecord, PerformanceRecord, Requirements


def filter_personnel(people: list[PersonnelRecord], req: Requirements) -> list[PersonnelRecord]:
    return [p for p in people if p.career_total_months >= req.min_career_months]


def filter_performance(perfs: list[PerformanceRecord], req: Requirements) -> list[PerformanceRecord]:
    return [p for p in perfs if p.amount >= req.similar_min_amount]
