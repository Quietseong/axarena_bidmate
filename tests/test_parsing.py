import glob
import os
import unicodedata

import pytest

from bidding_agent.parsing.extract import extract_text
from bidding_agent.parsing.requirements import parse_requirements


def _find(basename: str, parent_contains: str = "1"):
    for p in glob.glob("**/*", recursive=True):  # ASCII 패턴 — NFD 한글 경로 우회
        if (os.path.isfile(p)
                and unicodedata.normalize("NFC", os.path.basename(p)) == basename
                and parent_contains in unicodedata.normalize("NFC", os.path.basename(os.path.dirname(p)))):
            return p
    return None


NOTICE = _find("입찰공고문.pdf")
RFP = _find("제안요청서.hwp")


@pytest.mark.skipif(NOTICE is None, reason="샘플1 입찰공고문 없음")
def test_extract_text_from_pdf_notice():
    t = extract_text(NOTICE)
    assert "경북테크노파크" in t and "미래모빌리티" in t


@pytest.mark.skipif(RFP is None, reason="샘플1 제안요청서(hwp) 없음")
def test_extract_text_from_hwp_rfp():
    t = extract_text(RFP)
    assert "3년" in t and "0.25" in t  # 정량요건 prose 추출(표 셀은 손실되나 prose 보존)


@pytest.mark.skipif(NOTICE is None or RFP is None, reason="샘플1 문서 없음")
def test_parse_requirements_from_sample1_docs():
    req = parse_requirements(extract_text(NOTICE), extract_text(RFP))
    assert req.min_career_months == 36           # "경력이 3년 이상"
    assert req.similar_min_amount == 25_000_000   # "0.25억원 이상"
    assert req.similar_window_months == 36        # "최근 3년"
    assert "미래모빌리티" in req.task_name
