#!/usr/bin/env python3
"""
Honor of Kings Global Counter Data Auto-Updater
- Fetches latest HoK Camp / Hub stats (strips HTML tags & unescapes entities)
- Preserves all custom fields: avatar, difficulty, counterItems, items, flex lanes
- Re-sorts each hero's same-lane Top 5 counters by level > winRate > tier > pickRate
- Records updateStatus ("success" / "failed") and updatedAt for header monitoring
"""
import datetime
import html as html_lib
import json
import os
import re
import sys

try:
    import requests
except ImportError:
    requests = None

DATA_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "counters.json")
TIER_WEIGHT = {"S": 3, "A": 2, "B": 1, "C": 0}
SOURCE_URLS = [
    "https://hok.hub-game.com/en",
    "https://hok.hub-game.com/en/tier-list",
]


def fetch_latest_hub_stats():
    if requests is None:
        return None
    headers = {
        "User-Agent": "Mozilla/5.0 (compatible; Google-Agent; +https://developers.google.com/crawling/docs/crawlers-fetchers/google-agent)"
    }
    stats = {}
    pattern = re.compile(
        r"Tier\s+([SABC])\s+([A-Za-z0-9'\.\s()-]+?)\s+Win rate\s+(\d+(?:\.\d+)?)%\s*/\s*Pick rate\s+(\d+(?:\.\d+)?)%",
        re.IGNORECASE,
    )
    for url in SOURCE_URLS:
        try:
            resp = requests.get(url, headers=headers, timeout=15)
            if resp.status_code != 200:
                continue
            plain = html_lib.unescape(re.sub(r"<[^>]+>", " ", resp.text))
            plain = re.sub(r"\s+", " ", plain)
            for tier, name, wr, pr in pattern.findall(plain):
                key = name.strip().lower()
                stats[key] = {
                    "tier": tier.upper(),
                    "winRate": float(wr),
                    "pickRate": float(pr),
                }
        except Exception as exc:
            print(f"[warn] fetch {url} failed: {exc}", file=sys.stderr)
    return stats if stats else None


def main():
    with open(DATA_PATH, "r", encoding="utf-8") as f:
        dataset = json.load(f)

    live_stats = fetch_latest_hub_stats()
    hero_lookup = {(h["lane"], h["id"]): h for h in dataset.get("heroes", [])}

    updated_count = 0
    if live_stats:
        for h in dataset.get("heroes", []):
            candidates = [p.strip().lower() for p in h["nameEn"].split("/") if p.strip()]
            matched_stat = None
            for cand in candidates:
                if cand in live_stats:
                    matched_stat = live_stats[cand]
                    break
            if matched_stat:
                h["tier"] = matched_stat["tier"]
                h["winRate"] = matched_stat["winRate"]
                h["pickRate"] = matched_stat["pickRate"]
                updated_count += 1
        dataset["updateStatus"] = "success" if updated_count > 0 else "failed"
    else:
        dataset["updateStatus"] = "failed"

    for h in dataset.get("heroes", []):
        lane = h["lane"]
        counters = h.get("counters", [])
        counters.sort(
            key=lambda c: (
                c.get("level", 0),
                hero_lookup.get((lane, c["id"]), {}).get("winRate", 50.0),
                TIER_WEIGHT.get(hero_lookup.get((lane, c["id"]), {}).get("tier", "B"), 1),
                hero_lookup.get((lane, c["id"]), {}).get("pickRate", 1.0),
            ),
            reverse=True,
        )
        h["counters"] = counters[:5]

    dataset["updatedAt"] = datetime.date.today().isoformat()
    with open(DATA_PATH, "w", encoding="utf-8") as f:
        json.dump(dataset, f, ensure_ascii=False, indent=2)

    print(
        f"updateStatus={dataset['updateStatus']} matched_live={len(live_stats or {})} "
        f"updated_heroes={updated_count} date={dataset['updatedAt']}"
    )


if __name__ == "__main__":
    main()
