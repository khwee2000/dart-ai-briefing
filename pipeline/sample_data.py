"""API 키가 없을 때 화면을 보여주기 위한 샘플 데이터.

회사명은 모두 가상이며 실제 공시가 아니다. 화면에는 '샘플 데이터' 배지가 붙는다.
"""
from __future__ import annotations

from typing import List

SAMPLE_DISCLOSURES: List[dict] = [
    {"corp_name": "한빛반도체(가상)", "corp_cls": "Y", "stock_code": "", "report_nm": "주요사항보고서(자기주식취득신탁계약체결결정)", "rcept_no": "SAMPLE0001", "flr_nm": "한빛반도체(가상)", "rcept_dt": "", "rm": "유"},
    {"corp_name": "누리바이오(가상)", "corp_cls": "K", "stock_code": "", "report_nm": "주요사항보고서(유상증자결정)", "rcept_no": "SAMPLE0002", "flr_nm": "누리바이오(가상)", "rcept_dt": "", "rm": "코"},
    {"corp_name": "가람건설(가상)", "corp_cls": "Y", "stock_code": "", "report_nm": "단일판매ㆍ공급계약체결", "rcept_no": "SAMPLE0003", "flr_nm": "가람건설(가상)", "rcept_dt": "", "rm": "유"},
    {"corp_name": "다솜에너지(가상)", "corp_cls": "K", "stock_code": "", "report_nm": "매출액또는손익구조30%(대규모법인은15%)이상변경", "rcept_no": "SAMPLE0004", "flr_nm": "다솜에너지(가상)", "rcept_dt": "", "rm": "코"},
    {"corp_name": "로운게임즈(가상)", "corp_cls": "K", "stock_code": "", "report_nm": "주요사항보고서(전환사채권발행결정)", "rcept_no": "SAMPLE0005", "flr_nm": "로운게임즈(가상)", "rcept_dt": "", "rm": "코"},
    {"corp_name": "마루화학(가상)", "corp_cls": "Y", "stock_code": "", "report_nm": "현금ㆍ현물배당결정", "rcept_no": "SAMPLE0006", "flr_nm": "마루화학(가상)", "rcept_dt": "", "rm": "유"},
    {"corp_name": "바른제약(가상)", "corp_cls": "K", "stock_code": "", "report_nm": "횡령ㆍ배임혐의발생", "rcept_no": "SAMPLE0007", "flr_nm": "바른제약(가상)", "rcept_dt": "", "rm": "코"},
    {"corp_name": "새솔모빌리티(가상)", "corp_cls": "Y", "stock_code": "", "report_nm": "주요사항보고서(회사합병결정)", "rcept_no": "SAMPLE0008", "flr_nm": "새솔모빌리티(가상)", "rcept_dt": "", "rm": "유"},
    {"corp_name": "아름식품(가상)", "corp_cls": "Y", "stock_code": "", "report_nm": "[기재정정]단일판매ㆍ공급계약체결", "rcept_no": "SAMPLE0009", "flr_nm": "아름식품(가상)", "rcept_dt": "", "rm": "유"},
    {"corp_name": "자연소재(가상)", "corp_cls": "K", "stock_code": "", "report_nm": "최대주주변경", "rcept_no": "SAMPLE0010", "flr_nm": "자연소재(가상)", "rcept_dt": "", "rm": "코"},
    {"corp_name": "한빛반도체(가상)", "corp_cls": "Y", "stock_code": "", "report_nm": "임원ㆍ주요주주특정증권등소유상황보고서", "rcept_no": "SAMPLE0011", "flr_nm": "홍길동", "rcept_dt": "", "rm": ""},
    {"corp_name": "가람건설(가상)", "corp_cls": "Y", "stock_code": "", "report_nm": "기업설명회(IR)개최(안내공시)", "rcept_no": "SAMPLE0012", "flr_nm": "가람건설(가상)", "rcept_dt": "", "rm": "유"},
]

# 화면에서 AI 요약이 어떻게 보이는지 보여주기 위한 예시 (가상)
SAMPLE_SUMMARIES = {
    "SAMPLE0001": {
        "headline": "300억 원 규모 자사주 매입 신탁 계약",
        "bullets": [
            "증권사와 6개월간 300억 원 규모 자기주식 취득 신탁 계약 체결",
            "취득 목적은 주주가치 제고이며 소각 계획은 별도 공시 예정",
        ],
        "key_figures": [
            {"label": "계약 금액", "value": "300억 원"},
            {"label": "계약 기간", "value": "6개월"},
        ],
        "signal": "긍정",
        "signal_reason": "유통 주식 수 감소와 주주환원 의지를 보여주는 공시",
        "model": "sample",
    },
    "SAMPLE0002": {
        "headline": "주주배정 후 실권주 일반공모 유상증자",
        "bullets": [
            "신주 1,200만 주 발행, 운영자금과 임상 비용 조달 목적",
            "발행 주식 수가 기존 주식의 약 25% 수준으로 지분 희석 가능성",
        ],
        "key_figures": [
            {"label": "발행 주식 수", "value": "1,200만 주"},
            {"label": "예정 조달 금액", "value": "약 480억 원"},
            {"label": "증자 비율", "value": "약 25%"},
        ],
        "signal": "주의",
        "signal_reason": "자금 확보는 긍정적이나 기존 주주 지분 희석 규모가 큼",
        "model": "sample",
    },
    "SAMPLE0003": {
        "headline": "최근 매출 대비 18% 규모 공사 수주",
        "bullets": [
            "물류센터 신축 공사 단일 계약 체결",
            "계약 기간은 약 2년으로 매출 인식이 분산될 예정",
        ],
        "key_figures": [
            {"label": "계약 금액", "value": "1,850억 원"},
            {"label": "매출액 대비", "value": "18.2%"},
        ],
        "signal": "긍정",
        "signal_reason": "연 매출 대비 의미 있는 규모의 신규 수주",
        "model": "sample",
    },
}
