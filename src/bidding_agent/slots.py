"""완성본을 구성하는 '의미 슬롯' 데이터 모델 (ADR-0008).
인력·실적은 매칭으로 선택(matcher), 아래 슬롯은 DB에서 직접 전사(transcribe).
모든 값은 DB 사실 기반 — 비면 렌더러가 [확인 필요]로 채운다(생성 금지)."""
from dataclasses import dataclass, field


@dataclass
class CompanyInfo:
    """DB1_회사기본정보 → 입찰참가신청서·일반현황·서약·위임의 회사 식별정보."""
    fields: dict = field(default_factory=dict)  # 항목 → 내용 전체 보존

    def get(self, key: str, default: str = "") -> str:
        return self.fields.get(key, default)

    @property
    def name(self) -> str:
        return self.fields.get("회사명 (국문)", "")

    @property
    def name_en(self) -> str:
        return self.fields.get("회사명 (영문)", "")

    @property
    def ceo(self) -> str:
        return self.fields.get("대표자명", "")

    @property
    def biz_reg_no(self) -> str:
        return self.fields.get("사업자등록번호", "")

    @property
    def address(self) -> str:
        return self.fields.get("주소 (도로명)", "")

    @property
    def phone(self) -> str:
        return self.fields.get("대표 전화", "")


@dataclass
class HistoryItem:
    year: int
    month: int
    content: str
    category: str = ""


@dataclass
class FinancialStatus:
    """DB5_재무 → 제안사 경영상태. 금액 단위 천원(DB 표기 그대로 보존)."""
    years: list
    items: dict  # 항목 → {year: value}

    def value(self, item: str, year: int):
        return self.items.get(item, {}).get(year)

    @property
    def credit_rating(self) -> str:
        ratings = self.items.get("기업신용등급", {})
        for y in sorted((y for y in ratings if ratings[y] not in (None, "")), reverse=True):
            return str(ratings[y]).strip()
        return ""


@dataclass
class Agent:
    """DB6_대리인 → 위임장."""
    kind: str
    name: str
    birth: str
    dept: str
    position: str
    contact: str
    can_delegate: bool


@dataclass
class SanctionStatus:
    """DB7_제재이력 → 부정당업자 현황. 사실대로 전사(있으면 있다고)."""
    has_sanction: bool
    reason: str
    period: str
    org: str
    sanction_type: str
    nara_restricted: bool
    fields: dict = field(default_factory=dict)
