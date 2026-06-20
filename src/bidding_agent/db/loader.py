import glob
import os
import re

from openpyxl import load_workbook

from bidding_agent.models import PersonnelRecord, PerformanceRecord


def find_db_path(root: str) -> str:
    matches = glob.glob(os.path.join(root, "*.xlsx"))
    if len(matches) != 1:
        raise ValueError(f"expected exactly one .xlsx in {root}, found {len(matches)}")
    return matches[0]


def parse_career_to_months(text: str) -> int:
    if not text:
        return 0
    years = re.search(r"(\d+)\s*년", str(text))
    months = re.search(r"(\d+)\s*개월", str(text))
    return (int(years.group(1)) * 12 if years else 0) + (int(months.group(1)) if months else 0)


def _to_int(value) -> int:
    if value is None:
        return 0
    if isinstance(value, (int, float)):
        return int(value)  # 셀이 숫자(예: 50000000.0)면 그대로 — 문자열화 시 소수점이 자릿수로 오인됨
    s = re.sub(r"[^\d.\-]", "", str(value))  # 부호·소수점 보존(문자열 셀의 음수/소수 방지)
    try:
        return int(float(s)) if s not in ("", "-", ".", "-.") else 0
    except ValueError:
        return 0


def _norm(text) -> str:
    return re.sub(r"\s+", "", str(text or ""))  # 헤더 줄바꿈/공백 제거


def _load_sheet(path: str, sheet: str) -> tuple[dict, list]:
    wb = load_workbook(path, read_only=True, data_only=True)
    ws = wb[sheet]
    rows = list(ws.iter_rows(min_row=2, values_only=True))  # 2행=헤더, 3행~=데이터
    wb.close()
    if not rows:
        raise ValueError(f"sheet {sheet!r} in {path} has no header/data rows (min_row=2)")
    header = {_norm(v): i for i, v in enumerate(rows[0]) if v}
    return header, rows[1:]


def _col(header: dict, *aliases: str) -> int:
    for a in aliases:                       # 1차: 정확 일치 우선(부분일치 오결합 방지)
        na = _norm(a)
        if na in header:
            return header[na]
    for a in aliases:                       # 2차: 부분일치 — 단, 모호하면(2개 이상) 에러
        na = _norm(a)
        hits = [idx for key, idx in header.items() if na in key]
        if len(hits) == 1:
            return hits[0]
        if len(hits) > 1:
            raise KeyError(f"alias {a!r} ambiguous in header {list(header)}")
    raise KeyError(f"none of {aliases} in header {list(header)}")


def load_personnel(path: str) -> list[PersonnelRecord]:
    header, rows = _load_sheet(path, "DB3_인력")
    # 헤더명으로 매핑(위치 비의존). 주의: '경력 총합'은 완성본의 '해당분야근무경력'과
    # 의미가 다를 수 있음 — 공고요건 매칭 시 이 차이를 우선 확인할 것.
    ci = {k: _col(header, *v) for k, v in {
        "id": ("인력ID",), "name": ("성명",), "pos": ("직위", "직책"),
        "dept": ("소속", "부서"), "career": ("경력총합", "경력"),
        "duty": ("담당업무",), "cert": ("보유자격증", "자격증"), "edu": ("학위",),
    }.items()}
    out: list[PersonnelRecord] = []
    for r in rows:
        name = str(r[ci["name"]]).strip() if r[ci["name"]] else ""
        if not name:
            continue
        out.append(PersonnelRecord(
            person_id=str(r[ci["id"]] or ""), name=name,
            position=str(r[ci["pos"]] or ""), dept=str(r[ci["dept"]] or ""),
            career_total_months=parse_career_to_months(r[ci["career"]]),
            duty=str(r[ci["duty"]] or ""), certs=str(r[ci["cert"]] or ""),
            edu_degree=str(r[ci["edu"]] or ""),
            raw={nk: r[i] for nk, i in header.items()},  # 정규화 헤더명 → 값(연령 등 추가 컬럼 접근)
        ))
    return out


def load_performance(path: str) -> list[PerformanceRecord]:
    header, rows = _load_sheet(path, "DB4_수주실적")
    ci = {k: _col(header, *v) for k, v in {
        "task": ("과업명",), "client": ("발주처기관명", "발주처"),
        "start": ("수행기간(시작)", "시작"), "end": ("수행기간(종료)", "종료"),
        "amount": ("계약금액",), "cat": ("정책카테고리", "카테고리"),
        "kw": ("핵심키워드", "키워드"),
    }.items()}
    out: list[PerformanceRecord] = []
    for r in rows:
        task = str(r[ci["task"]]).strip() if r[ci["task"]] else ""
        if not task:
            continue
        out.append(PerformanceRecord(
            task_name=task, client=str(r[ci["client"]] or ""),
            start=str(r[ci["start"]] or ""), end=str(r[ci["end"]] or ""),
            amount=_to_int(r[ci["amount"]]), category=str(r[ci["cat"]] or ""),
            keywords=str(r[ci["kw"]] or ""), raw={"row": r},
        ))
    return out
