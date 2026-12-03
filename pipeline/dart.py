"""OpenDART API 클라이언트 (표준 라이브러리만 사용).

- 공시검색: https://opendart.fss.or.kr/guide/detail.do?apiGrpCd=DS001&apiId=2019001
- 공시서류원본파일: https://opendart.fss.or.kr/guide/detail.do?apiGrpCd=DS001&apiId=2019003
"""
from __future__ import annotations

import io
import json
import re
import time
import urllib.parse
import urllib.request
import zipfile
from html import unescape
from typing import Dict, List

BASE_URL = "https://opendart.fss.or.kr/api"
VIEWER_URL = "https://dart.fss.or.kr/dsaf001/main.do?rcpNo={rcept_no}"

# corp_cls: Y=유가증권, K=코스닥, N=코넥스, E=기타
MARKETS = {"Y": "KOSPI", "K": "KOSDAQ", "N": "KONEX", "E": "기타"}


class DartError(RuntimeError):
    pass


def _get(path: str, params: Dict[str, str], timeout: int = 30) -> bytes:
    url = f"{BASE_URL}/{path}?{urllib.parse.urlencode(params)}"
    req = urllib.request.Request(url, headers={"User-Agent": "dart-ai-briefing/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def fetch_disclosures(api_key: str, date: str, max_pages: int = 30) -> List[dict]:
    """date(YYYYMMDD)에 접수된 상장사(KOSPI·KOSDAQ) 공시 목록을 모두 가져온다."""
    items: List[dict] = []
    for corp_cls in ("Y", "K"):
        page = 1
        while page <= max_pages:
            raw = _get("list.json", {
                "crtfc_key": api_key,
                "bgn_de": date,
                "end_de": date,
                "corp_cls": corp_cls,
                "page_no": str(page),
                "page_count": "100",
            })
            data = json.loads(raw)
            status = data.get("status")
            if status == "013":  # 조회된 데이터 없음
                break
            if status != "000":
                raise DartError(f"DART list.json 오류 {status}: {data.get('message')}")
            items.extend(data.get("list", []))
            if page >= int(data.get("total_page", 1)):
                break
            page += 1
            time.sleep(0.2)
    return items


def fetch_document_text(api_key: str, rcept_no: str, max_chars: int = 15000) -> str:
    """공시 원문(zip 안의 XML)을 받아 태그를 제거한 텍스트로 돌려준다.

    원문은 수십만 자가 되기도 해서 앞부분 max_chars만 쓴다.
    주요사항보고서는 핵심 내용(결정 사항, 금액, 일정)이 앞쪽 표에 모여 있다.
    """
    raw = _get("document.xml", {"crtfc_key": api_key, "rcept_no": rcept_no}, timeout=60)
    if not raw.startswith(b"PK"):
        # zip이 아니면 오류 응답(XML/JSON)이다
        raise DartError(f"원문 다운로드 실패 ({rcept_no}): {raw[:200]!r}")
    texts = []
    with zipfile.ZipFile(io.BytesIO(raw)) as zf:
        for name in sorted(zf.namelist()):
            body = zf.read(name)
            for enc in ("utf-8", "euc-kr", "cp949"):
                try:
                    texts.append(body.decode(enc))
                    break
                except UnicodeDecodeError:
                    continue
    text = clean_markup(" ".join(texts))
    return text[:max_chars]


def clean_markup(markup: str) -> str:
    text = re.sub(r"<[^>]+>", " ", markup)
    text = unescape(text)
    return re.sub(r"\s+", " ", text).strip()


def viewer_url(rcept_no: str) -> str:
    return VIEWER_URL.format(rcept_no=rcept_no)
