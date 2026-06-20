"""전사 슬롯 로더 — DB1/2/5/6/7을 슬롯 객체로 읽는다 (ADR-0008).
시트별 헤더 위치가 다름: DB1/2/5/7은 1행 제목·2행 헤더·3행~ 데이터,
DB6은 1행 헤더·2행~ 데이터. 값은 DB 그대로(생성/추정 금지)."""
import re

from openpyxl import load_workbook

from bidding_agent.slots import (
    CompanyInfo, HistoryItem, FinancialStatus, Agent, SanctionStatus,
)


def _rows(path: str, sheet: str) -> list:
    wb = load_workbook(path, read_only=True, data_only=True)
    ws = wb[sheet]
    rows = list(ws.iter_rows(values_only=True))  # 0-index: rows[0]=엑셀1행
    wb.close()
    return rows


def _s(v) -> str:
    return "" if v is None else str(v).strip()


def _int(v) -> int:
    return int(float(v)) if v not in (None, "") else 0


def load_company_info(path: str) -> CompanyInfo:
    fields = {}
    for r in _rows(path, "DB1_회사기본정보")[2:]:  # 3행~ 데이터
        if r and _s(r[0]):
            fields[_s(r[0])] = _s(r[1])
    return CompanyInfo(fields=fields)


def load_history(path: str) -> list[HistoryItem]:
    out = []
    for r in _rows(path, "DB2_연혁")[2:]:  # 3행~ 데이터
        if not (r and _s(r[2])):
            continue
        expose = _s(r[4]).upper()
        if expose and expose != "Y":  # 노출 여부 N은 제외
            continue
        out.append(HistoryItem(
            year=_int(r[0]), month=_int(r[1]), content=_s(r[2]), category=_s(r[3]),
        ))
    return out


def load_financials(path: str) -> FinancialStatus:
    rows = _rows(path, "DB5_재무")
    header = rows[1]  # 2행 헤더: 항목, 2022년, ...
    years, cols = [], []
    for i, c in enumerate(header):
        m = re.search(r"(20\d{2})", _s(c))
        if m:
            years.append(int(m.group(1)))
            cols.append(i)
    items = {}
    for r in rows[2:]:  # 3행~ 데이터
        if not (r and _s(r[0])):
            continue
        items[_s(r[0])] = {years[j]: r[cols[j]] for j in range(len(years))}
    return FinancialStatus(years=years, items=items)


def load_agents(path: str) -> list[Agent]:
    out = []
    for r in _rows(path, "DB6_대리인")[1:]:  # 2행~ 데이터 (1행 헤더)
        if not (r and _s(r[1])):
            continue
        out.append(Agent(
            kind=_s(r[0]), name=_s(r[1]), birth=_s(r[2]), dept=_s(r[5]),
            position=_s(r[6]), contact=_s(r[7]), can_delegate=(_s(r[8]).upper() == "Y"),
        ))
    return out


def load_sanctions(path: str) -> SanctionStatus:
    fields = {}
    for r in _rows(path, "DB7_제재이력")[2:]:  # 3행~ 데이터
        if r and _s(r[0]):
            fields[_s(r[0])] = _s(r[1])
    nara = fields.get("나라장터 입찰참가자격 제한 여부", "")
    return SanctionStatus(
        has_sanction=(fields.get("제재 여부 (최근 3년)", "") == "있음"),
        reason=fields.get("처분 사유", ""),
        period=fields.get("처분 기간", ""),
        org=fields.get("처분 기관", ""),
        sanction_type=fields.get("처분 유형", ""),
        nara_restricted=(nara not in ("아니오", "", "제한없음")),
        fields=fields,
    )
