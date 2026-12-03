"""Claude로 공시 원문을 투자자 관점에서 요약한다.

구조화 출력(output_config.format)으로 JSON 스키마를 강제하므로
파싱 실패 없이 프런트엔드에 바로 넣을 수 있다.
"""
from __future__ import annotations

import json
from typing import Optional

MODEL = "claude-opus-5-5"

SYSTEM_PROMPT = """당신은 증권사 리서치센터의 공시 분석 애널리스트입니다.
DART 공시 원문을 읽고 개인 투자자가 30초 안에 핵심을 파악할 수 있게 정리합니다.

원칙:
- 원문에 있는 사실과 숫자만 씁니다. 원문에 없는 수치나 전망을 만들지 않습니다.
- 금액은 원문 단위를 유지하되 읽기 쉽게 억 원 단위 환산을 덧붙여도 됩니다.
- 시가총액 대비 규모, 희석률, 매출 대비 비중처럼 판단에 필요한 비율이 원문에 있으면 꼭 넣습니다.
- signal은 공시 내용이 기존 주주에게 일반적으로 어떤 의미인지에 대한 해석입니다.
  긍정(주주가치 증가 가능성), 부정(주주가치 훼손 가능성), 주의(해석이 엇갈리거나 조건에 따라 다름), 중립(정보성).
- 투자 권유나 매수/매도 의견은 쓰지 않습니다."""

SCHEMA = {
    "type": "object",
    "properties": {
        "headline": {"type": "string", "description": "한 줄 요약 (40자 이내)"},
        "bullets": {
            "type": "array",
            "items": {"type": "string"},
            "description": "핵심 내용 2~4개",
        },
        "key_figures": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "label": {"type": "string"},
                    "value": {"type": "string"},
                },
                "required": ["label", "value"],
                "additionalProperties": False,
            },
            "description": "핵심 수치 (금액, 비율, 일정 등) 최대 4개",
        },
        "signal": {"type": "string", "enum": ["긍정", "부정", "주의", "중립"]},
        "signal_reason": {"type": "string", "description": "signal 판단 근거 한 문장"},
    },
    "required": ["headline", "bullets", "key_figures", "signal", "signal_reason"],
    "additionalProperties": False,
}


class Summarizer:
    def __init__(self) -> None:
        import anthropic  # API 키가 있을 때만 필요하므로 지연 import

        self._anthropic = anthropic
        self.client = anthropic.Anthropic()

    def summarize(self, corp_name: str, report_nm: str, document_text: str) -> Optional[dict]:
        anthropic = self._anthropic
        user_content = (
            f"회사: {corp_name}\n공시 제목: {report_nm}\n\n"
            f"<공시원문>\n{document_text}\n</공시원문>"
        )
        try:
            response = self.client.beta.messages.create(
                model=MODEL,
                max_tokens=4000,
                system=SYSTEM_PROMPT,
                messages=[{"role": "user", "content": user_content}],
                # 정형화된 요약 작업이라 effort는 low로 충분하다
                output_config={
                    "effort": "low",
                    "format": {"type": "json_schema", "schema": SCHEMA},
                },
                # 안전 분류기가 요청을 거절하면 서버에서 다른 모델로 자동 재시도
                betas=["server-side-fallback-2026-07-01"],
                fallbacks="default",
            )
        except anthropic.RateLimitError as e:
            print(f"  [rate limit] {corp_name}: {e.message}")
            return None
        except anthropic.APIStatusError as e:
            print(f"  [API 오류 {e.status_code}] {corp_name}: {e.message}")
            return None
        except anthropic.APIConnectionError:
            print(f"  [네트워크 오류] {corp_name}")
            return None

        if response.stop_reason in ("refusal", "max_tokens"):
            print(f"  [요약 건너뜀: {response.stop_reason}] {corp_name}")
            return None
        text = next((b.text for b in response.content if b.type == "text"), None)
        if text is None:
            return None
        result = json.loads(text)
        result["model"] = response.model
        return result
