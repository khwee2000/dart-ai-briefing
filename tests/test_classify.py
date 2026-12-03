import pytest

from pipeline.classify import classify


@pytest.mark.parametrize("report_nm, category, importance, signal", [
    ("주요사항보고서(자기주식취득결정)", "주주환원", 3, "긍정"),
    ("주요사항보고서(자기주식취득신탁계약해지결정)", "주주환원", 2, "주의"),
    ("주요사항보고서(자기주식처분결정)", "주주환원", 2, "주의"),
    ("주요사항보고서(유상증자결정)", "자금조달", 3, "주의"),
    ("주요사항보고서(무상증자결정)", "주주환원", 3, "긍정"),
    ("주요사항보고서(전환사채권발행결정)", "자금조달", 2, "주의"),
    ("단일판매ㆍ공급계약체결", "수주·계약", 2, "긍정"),
    ("단일판매ㆍ공급계약해지", "수주·계약", 2, "부정"),
    ("매출액또는손익구조30%(대규모법인은15%)이상변경", "실적", 3, "주의"),
    ("연결재무제표기준영업(잠정)실적(공정공시)", "실적", 3, "주의"),
    ("횡령ㆍ배임혐의발생", "리스크", 3, "부정"),
    ("주요사항보고서(감자결정)", "자본변동", 3, "부정"),
    ("최대주주변경", "지배구조", 3, "주의"),
    ("주요사항보고서(회사합병결정)", "M&A·구조개편", 3, "주의"),
    ("분기보고서 (2026.09)", "정기공시", 1, "중립"),
    ("임원ㆍ주요주주특정증권등소유상황보고서", "지분변동", 1, "중립"),
    ("처음 보는 공시 제목", "기타", 1, "중립"),
])
def test_rules(report_nm, category, importance, signal):
    c = classify(report_nm)
    assert (c["category"], c["importance"], c["signal"]) == (category, importance, signal)


def test_correction_lowers_importance():
    c = classify("[기재정정]주요사항보고서(유상증자결정)")
    assert c["is_correction"] is True
    assert c["category"] == "자금조달"
    assert c["importance"] == 2


def test_correction_never_below_one():
    assert classify("[기재정정]분기보고서 (2026.09)")["importance"] == 1


def test_whitespace_is_ignored():
    assert classify("단일판매 ㆍ 공급계약 체결")["category"] == "수주·계약"
