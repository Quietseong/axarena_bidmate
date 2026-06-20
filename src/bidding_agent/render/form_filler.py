"""서식 PDF 자동 채우기 엔진 (Phase 8 — PDF→HWPX 자동 재조립).

업로드된 빈 서식 PDF의 표 격자를 pdfplumber로 자동 추출(행·열·셀텍스트·컬럼폭)하고,
그 비율 그대로 HWPX 표로 재조립한 뒤 CompletionDraft 데이터로 빈 칸을 채운다.
서식마다 코드를 짜지 않는다 — key-value는 라벨 동의어 사전, 그리드는 헤더 키워드 매핑.
모르는 표는 빈 구조 그대로 충실 재현. 출력은 편집가능 HWPX(검토용 초안, HITL).
"""
from dataclasses import dataclass

import pdfplumber

from bidding_agent.draft import CompletionDraft
from bidding_agent.render.proposal_forms import (
    _CONFIRM, TEXT_WIDTH, _age_from_birth, _birth_of, _career_str, _new_doc,
    _page_break, _table,
)


def _norm(s) -> str:
    """라벨 매칭용 정규화 — 모든 공백 제거(pdfplumber는 양끝맞춤 텍스트를 '회 사 명'으로 추출)."""
    return "".join(str(s or "").split())


@dataclass
class ExtractedTable:
    page: int
    grid: list          # list[list[str]]  (빈 셀은 "")
    widths: list        # 컬럼 세그먼트 폭(상대 비율로 사용)

    @property
    def ncol(self) -> int:
        return max((len(r) for r in self.grid), default=0)


def extract_tables(pdf_path: str) -> list[ExtractedTable]:
    """서식 PDF의 모든 테두리 표를 격자+컬럼폭으로 추출."""
    out: list[ExtractedTable] = []
    with pdfplumber.open(pdf_path) as pdf:
        for i, page in enumerate(pdf.pages, start=1):
            for t in page.find_tables():
                grid = [[(c or "") for c in row] for row in t.extract()]
                if not grid:
                    continue
                xs = sorted({round(c[0]) for c in t.cells} | {round(c[2]) for c in t.cells})
                widths = [xs[j + 1] - xs[j] for j in range(len(xs) - 1)]
                out.append(ExtractedTable(page=i, grid=grid, widths=widths))
    return out


# --------------------------------------------------- key-value 라벨 사전
def _kv_value_map(draft: CompletionDraft) -> dict:
    c = draft.company
    return {
        "회사명": c.name, "회사명(국문)": c.name, "상호": c.name,
        "상호(법인명)": c.name, "법인명": c.name, "업체명": c.name,
        "대표자": c.ceo, "대표자성명": c.ceo, "대표이사": c.ceo,
        "사업분야": c.get("주요 업종/사업분야"), "주요사업분야": c.get("주요 업종/사업분야"),
        "주소": c.address, "사업장소재지": c.address, "주소(도로명)": c.address,
        "전화번호": c.phone, "대표전화": c.phone, "연락처": c.phone, "전화": c.phone,
        "회사설립년도": c.get("설립일"), "설립일": c.get("설립일"), "회사설립일": c.get("설립일"),
        "사업자등록번호": c.biz_reg_no, "사업자번호": c.biz_reg_no, "사업자등록번호(법인번호)": c.biz_reg_no,
    }


def _fill_kv_row(row: list, vmap: dict) -> list:
    """라벨 셀 다음(오른쪽)의 빈 값 셀을 사전 값으로 채운 새 행을 반환."""
    out = list(row)
    for i in range(len(out) - 1):
        val = vmap.get(_norm(out[i]))
        if val and not _norm(out[i + 1]):
            out[i + 1] = str(val)
    return out


# --------------------------------------------------- 그리드 표(실적/인력) 컬럼 매핑
def _is_perf_grid(header_norm: list) -> bool:
    joined = " ".join(header_norm)
    return ("사업명" in joined) and ("계약금액" in joined or "발주처" in joined)


def _is_personnel_grid(header_norm: list) -> bool:
    joined = " ".join(header_norm)
    return ("성명" in joined) and ("참여율" in joined or "근무경력" in joined)


def _perf_cell(col_norm: str, i: int, sf) -> str:
    r = sf.record
    if "연번" in col_norm:
        return str(i + 1)
    if "사업명" in col_norm:
        return r.task_name
    if "기간" in col_norm:
        return f"{r.start}~{r.end}"
    if "금액" in col_norm:
        return f"{r.amount:,}"
    if "발주처" in col_norm:
        return r.client
    return ""


def _personnel_cell(col_norm: str, i: int, sp) -> str:
    r = sp.record
    if "구분" in col_norm:
        return "전담참여" if i == 0 else ""
    if "분야" in col_norm:
        return "사업책임자" if sp.is_pm_candidate else (r.dept or _CONFIRM)
    if "성명" in col_norm:
        return r.name
    if "연령" in col_norm:
        age = _age_from_birth(_birth_of(r))
        return str(age) if age is not None else _CONFIRM
    if "직위" in col_norm:
        return r.position
    if "학력" in col_norm:
        return r.edu_degree or _CONFIRM
    if "자격증" in col_norm:
        return r.certs or _CONFIRM
    if "경력" in col_norm:
        return _career_str(r.career_total_months)
    if "참여율" in col_norm:
        return _CONFIRM
    return ""


def _grid_rows(header: list, items: list, cell_fn) -> list:
    cols_norm = [_norm(h) for h in header]
    rows = []
    for i, it in enumerate(items):
        rows.append([cell_fn(cn, i, it) for cn in cols_norm])
    if not rows:
        rows = [[("" if j else _CONFIRM) for j in range(len(header))]]
    return rows


# --------------------------------------------------- 조립
def fill_form(form_pdf: str, draft: CompletionDraft, out_path: str) -> str:
    """빈 서식 PDF를 draft로 채워 편집가능 HWPX로 저장하고 경로 반환. (HITL 검토용 초안)"""
    doc = _new_doc()
    _table(doc, None, [["※ 본 산출물은 서식 PDF를 자동 추출·채운 검토용 초안입니다. "
                        "최종 확정·제출 책임은 담당자에게 있습니다."]], shade_header=False)
    vmap = _kv_value_map(draft)
    prev_page = None
    for et in extract_tables(form_pdf):
        if prev_page is not None and et.page != prev_page:
            _page_break(doc)
        prev_page = et.page

        header = et.grid[0]
        header_norm = [_norm(h) for h in header]
        weights = et.widths if len(et.widths) == et.ncol else None

        if _is_perf_grid(header_norm):
            rows = _grid_rows(header, draft.performance, _perf_cell)
            _table(doc, header, rows, weights=weights)
        elif _is_personnel_grid(header_norm):
            rows = _grid_rows(header, draft.personnel, _personnel_cell)
            _table(doc, header, rows, weights=weights)
        else:
            rows = [_fill_kv_row(r, vmap) for r in et.grid]
            _table(doc, None, rows, weights=weights, shade_header=False)

    doc.save_to_path(out_path)
    return out_path
