"""공시 수집 → 분류 → AI 요약 → 정적 JSON 생성.

사용법:
    python -m pipeline.run                    # 오늘(KST) 공시
    python -m pipeline.run --date 20261202    # 특정 날짜

환경 변수:
    DART_API_KEY       없으면 샘플 데이터 모드
    ANTHROPIC_API_KEY  없으면 AI 요약 없이 규칙 기반 분류만
"""
from __future__ import annotations

import argparse
import json
import os
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Dict, List, Optional

from . import dart
from .classify import classify
from .sample_data import SAMPLE_DISCLOSURES, SAMPLE_SUMMARIES

KST = timezone(timedelta(hours=9))
ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "docs" / "data"
SIGNAL_ORDER = {"부정": 0, "주의": 1, "긍정": 2, "중립": 3}
MAX_HISTORY = 60


def build_item(raw: dict) -> dict:
    c = classify(raw["report_nm"])
    rcept_no = raw["rcept_no"]
    return {
        "rcept_no": rcept_no,
        "corp_name": raw["corp_name"],
        "market": dart.MARKETS.get(raw.get("corp_cls", ""), "기타"),
        "stock_code": raw.get("stock_code") or "",
        "report_nm": raw["report_nm"].strip(),
        "filer": raw.get("flr_nm", ""),
        "url": None if rcept_no.startswith("SAMPLE") else dart.viewer_url(rcept_no),
        **c,
        "ai": None,
    }


def sort_key(item: dict):
    signal = (item["ai"] or {}).get("signal", item["signal"])
    return (-item["importance"], SIGNAL_ORDER.get(signal, 9), item["corp_name"])


def stats(items: List[dict]) -> dict:
    def final_signal(i: dict) -> str:
        return (i["ai"] or {}).get("signal", i["signal"])

    return {
        "total": len(items),
        "key": sum(1 for i in items if i["importance"] == 3),
        "summarized": sum(1 for i in items if i["ai"]),
        "signals": {s: sum(1 for i in items if final_signal(i) == s) for s in SIGNAL_ORDER},
    }


def load_previous_summaries(path: Path) -> Dict[str, dict]:
    """같은 날짜를 다시 돌릴 때 이미 만든 요약은 재사용해 API 비용을 아낀다."""
    if not path.exists():
        return {}
    prev = json.loads(path.read_text(encoding="utf-8"))
    return {i["rcept_no"]: i["ai"] for i in prev.get("items", []) if i.get("ai")}


def summarize_items(items: List[dict], dart_key: str, limit: int, cache: Dict[str, dict]) -> None:
    from .summarize import Summarizer

    summarizer = Summarizer()
    targets = [i for i in items if i["importance"] >= 2]
    done = 0
    for item in targets:
        if item["rcept_no"] in cache:
            item["ai"] = cache[item["rcept_no"]]
            continue
        if done >= limit:
            continue
        print(f"  요약 중: {item['corp_name']} - {item['report_nm']}")
        try:
            text = dart.fetch_document_text(dart_key, item["rcept_no"])
        except Exception as e:  # 원문 실패는 해당 공시만 건너뛴다
            print(f"    원문 실패: {e}")
            continue
        item["ai"] = summarizer.summarize(item["corp_name"], item["report_nm"], text)
        done += 1
        time.sleep(0.5)


def write_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")


def update_index(date_iso: Optional[str]) -> None:
    """실데이터 날짜가 하나라도 있으면 live, 없으면 sample 모드로 화면을 띄운다."""
    index_path = DATA_DIR / "index.json"
    index = json.loads(index_path.read_text(encoding="utf-8")) if index_path.exists() else {}
    dates = list(index.get("dates", []))
    if date_iso and date_iso not in dates:
        dates.append(date_iso)
    dates = sorted(dates, reverse=True)[:MAX_HISTORY]
    write_json(index_path, {
        "mode": "live" if dates else "sample",
        "latest": dates[0] if dates else None,
        "dates": dates,
        "updated_at": datetime.now(KST).isoformat(timespec="seconds"),
    })


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--date", help="YYYYMMDD (기본: 오늘 KST)")
    parser.add_argument("--max-summaries", type=int, default=int(os.getenv("MAX_SUMMARIES", "15")))
    args = parser.parse_args()

    date = args.date or datetime.now(KST).strftime("%Y%m%d")
    date_iso = f"{date[:4]}-{date[4:6]}-{date[6:]}"
    dart_key = os.getenv("DART_API_KEY", "").strip()
    has_llm = bool(os.getenv("ANTHROPIC_API_KEY", "").strip())
    generated_at = datetime.now(KST).isoformat(timespec="seconds")

    if not dart_key:
        print("DART_API_KEY 없음 → 샘플 데이터 모드")
        items = [build_item(r) for r in SAMPLE_DISCLOSURES]
        for item in items:
            item["ai"] = SAMPLE_SUMMARIES.get(item["rcept_no"])
        items.sort(key=sort_key)
        write_json(DATA_DIR / "sample.json", {
            "date": date_iso, "mode": "sample", "generated_at": generated_at,
            "stats": stats(items), "items": items,
        })
        update_index(None)
        return

    print(f"{date_iso} 공시 수집 중...")
    raws = dart.fetch_disclosures(dart_key, date)
    items = [build_item(r) for r in raws]
    print(f"  {len(items)}건 수집, 중요도 3: {sum(i['importance'] == 3 for i in items)}건")

    out_path = DATA_DIR / f"{date_iso}.json"
    if has_llm:
        summarize_items(items, dart_key, args.max_summaries, load_previous_summaries(out_path))
    else:
        print("ANTHROPIC_API_KEY 없음 → AI 요약 생략")

    items.sort(key=sort_key)
    write_json(out_path, {
        "date": date_iso, "mode": "live", "generated_at": generated_at,
        "stats": stats(items), "items": items,
    })
    update_index(date_iso)
    print(f"완료: {out_path.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
