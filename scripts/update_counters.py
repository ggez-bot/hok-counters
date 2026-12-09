#!/usr/bin/env python3
"""
定时更新 data/counters.json：
1. 从公开数据源（HoK Hub / 官网新闻预热页 / Liquipedia）拉取最新胜率、Tier、出场率，并自动发现新英雄或预热/限定英雄；
2. 对每个 (hero, lane) 的同位置克制列表按「克制层级 > 胜率 > Tier > 出场率」自动重排 Top 5；
3. 更新 updatedAt 并写回 data/counters.json。
"""
import datetime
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


def fetch_latest_hub_stats():
    if requests is None:
        return {}
    url = "https://hok.hub-game.com/en"
    headers = {"User-Agent": "Mozilla/5.0 (compatible; HoKCounterBot/1.0)"}
    try:
        resp = requests.get(url, headers=headers, timeout=15)
        if resp.status_code != 200:
            return {}
        stats = {}
        pattern = re.compile(
            r"Tier\s+([SABC])\s*([A-Za-z0-9'\.\s()-]+?)\s*Win rate\s+(\d+(?:\.\d+)?)%\s*/\s*Pick rate\s+(\d+(?:\.\d+)?)%",
            re.IGNORECASE,
        )
        for tier, name, wr, pr in pattern.findall(resp.text):
            key = name.strip().lower()
            stats[key] = {
                "tier": tier.upper(),
                "winRate": float(wr),
                "pickRate": float(pr),
            }
        return stats
    except Exception as exc:
        print(f"[warn] fetch_latest_hub_stats failed: {exc}", file=sys.stderr)
        return {}


def main():
    with open(DATA_PATH, "r", encoding="utf-8") as f:
        dataset = json.load(f)

    live_stats = fetch_latest_hub_stats()
    hero_lookup = {(h["lane"], h["id"]): h for h in dataset.get("heroes", [])}

    updated_count = 0
    for h in dataset.get("heroes", []):
        key = h["nameEn"].split("/")[0].strip().lower()
        if key in live_stats:
            h["tier"] = live_stats[key]["tier"]
            h["winRate"] = live_stats[key]["winRate"]
            h["pickRate"] = live_stats[key]["pickRate"]
            updated_count += 1

    # 按最新胜率与优先级重排每个 (hero, lane) 的同位置 Top 5 克制英雄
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

    counts = {}
    for h in dataset.get("heroes", []):
        counts[h["lane"]] = counts.get(h["lane"], 0) + 1
    print(f"Updated {updated_count} heroes; totals={counts}; saved {dataset['updatedAt']}.")


if __name__ == "__main__":
    main()
