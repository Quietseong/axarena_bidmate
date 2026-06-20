"""문서 텍스트 추출 (Phase 5) — 공고/제안요청서/서식의 PDF·HWP·HWPX → 텍스트.

PDF=pypdf, HWP=pyhwp(hwp5 TextTransform), HWPX=python-hwpx.
주의: HWP 표 셀은 hwp5에서 <표> 플레이스홀더로 떨어진다(prose 수치는 보존). 표 셀 추출은 후속."""
import io
import os


def extract_text(path: str) -> str:
    ext = os.path.splitext(path)[1].lower()
    if ext == ".pdf":
        from pypdf import PdfReader
        return "\n".join((page.extract_text() or "") for page in PdfReader(path).pages)
    if ext == ".hwp":
        from hwp5.hwp5txt import TextTransform, Hwp5File
        buf = io.BytesIO()
        TextTransform().transform_hwp5_to_text(Hwp5File(path), buf)
        return buf.getvalue().decode("utf-8", "replace")
    if ext == ".hwpx":
        from hwpx.document import HwpxDocument
        return HwpxDocument.open(path).export_text()
    raise ValueError(f"unsupported document type: {ext!r}")
