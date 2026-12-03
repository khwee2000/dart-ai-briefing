"""공시 제목(report_nm) 기반 규칙 분류기.

LLM 없이도 돌아가는 1차 필터다. 하루 수천 건의 공시 중
투자자가 먼저 봐야 할 것(중요도 3)을 골라내고, AI 요약 대상을 정한다.
신호(긍정/부정/주의/중립)는 공시 유형의 일반적인 해석일 뿐이며 투자 판단이 아니다.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import List, Tuple

POSITIVE, NEGATIVE, CAUTION, NEUTRAL = "긍정", "부정", "주의", "중립"


@dataclass(frozen=True)
class Rule:
    keywords: Tuple[str, ...]
    category: str
    importance: int  # 1(참고) ~ 3(핵심)
    signal: str


# 위에서부터 먼저 일치하는 규칙을 적용한다. 더 구체적인 규칙을 위에 둔다.
RULES: List[Rule] = [
    # 리스크
    Rule(("횡령", "배임"), "리스크", 3, NEGATIVE),
    Rule(("상장폐지", "관리종목", "매매거래정지", "거래정지", "불성실공시법인"), "리스크", 3, NEGATIVE),
    Rule(("회생절차", "파산", "부도", "영업정지"), "리스크", 3, NEGATIVE),
    Rule(("소송등의제기", "소송등의판결"), "리스크", 2, NEGATIVE),
    # 주주환원
    Rule(("자기주식소각", "주식소각결정"), "주주환원", 3, POSITIVE),
    Rule(("자기주식취득신탁계약해지", "자기주식처분"), "주주환원", 2, CAUTION),
    Rule(("자기주식취득",), "주주환원", 3, POSITIVE),
    Rule(("무상증자",), "주주환원", 3, POSITIVE),
    Rule(("현금ㆍ현물배당", "현금배당", "배당결정"), "주주환원", 2, POSITIVE),
    # 자금조달·자본변동
    Rule(("감자결정",), "자본변동", 3, NEGATIVE),
    Rule(("유상증자",), "자금조달", 3, CAUTION),
    Rule(("전환사채", "신주인수권부사채", "교환사채"), "자금조달", 2, CAUTION),
    # 지배구조·M&A
    Rule(("최대주주변경",), "지배구조", 3, CAUTION),
    Rule(("합병", "분할", "주식교환", "주식이전"), "M&A·구조개편", 3, CAUTION),
    Rule(("타법인주식및출자증권취득", "영업양수", "유형자산양수", "자산양수"), "M&A·구조개편", 2, CAUTION),
    Rule(("타법인주식및출자증권처분", "영업양도", "유형자산양도", "자산양도"), "M&A·구조개편", 2, CAUTION),
    # 영업
    Rule(("공급계약해지", "판매ㆍ공급계약해지"), "수주·계약", 2, NEGATIVE),
    Rule(("단일판매ㆍ공급계약", "공급계약체결"), "수주·계약", 2, POSITIVE),
    Rule(("손익구조", "영업(잠정)실적", "잠정실적"), "실적", 3, CAUTION),
    Rule(("신규시설투자",), "투자", 2, POSITIVE),
    # 참고성 공시
    Rule(("사업보고서", "반기보고서", "분기보고서", "감사보고서"), "정기공시", 1, NEUTRAL),
    Rule(("기업설명회",), "IR", 1, NEUTRAL),
    Rule(("소유상황보고서", "대량보유상황보고서", "주식등의대량보유"), "지분변동", 1, NEUTRAL),
]

DEFAULT = Rule((), "기타", 1, NEUTRAL)
CORRECTION_RE = re.compile(r"^\[(기재정정|첨부정정|첨부추가|변경등록|연장결정|발행조건확정|정정명령부과|정정제출요구)\]")


def normalize(report_nm: str) -> str:
    return re.sub(r"\s+", "", report_nm)


def classify(report_nm: str) -> dict:
    name = normalize(report_nm)
    is_correction = bool(CORRECTION_RE.match(name))
    body = CORRECTION_RE.sub("", name)
    rule = next((r for r in RULES if any(k in body for k in r.keywords)), DEFAULT)
    importance = rule.importance
    if is_correction:
        # 정정공시는 원공시보다 한 단계 낮춘다 (최소 1)
        importance = max(1, importance - 1)
    return {
        "category": rule.category,
        "importance": importance,
        "signal": rule.signal,
        "is_correction": is_correction,
    }
