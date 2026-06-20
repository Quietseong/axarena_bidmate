from dataclasses import dataclass, field


@dataclass
class PersonnelRecord:
    person_id: str
    name: str
    position: str
    dept: str
    career_total_months: int
    duty: str
    certs: str
    edu_degree: str
    raw: dict = field(default_factory=dict)


@dataclass
class PerformanceRecord:
    task_name: str
    client: str
    start: str
    end: str
    amount: int
    category: str
    keywords: str
    raw: dict = field(default_factory=dict)


@dataclass
class Requirements:
    task_name: str
    min_career_months: int
    similar_min_amount: int
    similar_window_months: int
    client_org: str = ""


@dataclass
class Recommendation:
    kind: str
    ref: str
    rationale: str
    is_pm_candidate: bool = False
