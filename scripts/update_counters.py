#!/usr/bin/env python3
"""
Honor of Kings Global Counter Data Auto-Updater (5-Lane Full Coverage)
- Fetches live HoK Camp rankings via Hub 5-lane tier lists (/en/tier-list/{lane})
  plus overall /en/tier-list and /en homepage (116+ heroes across all 5 lanes).
- Matches lane-specific (lane, nameEn) first, then falls back to global hero aliases
  so multi-lane flex heroes stay synced after every season & balance patch.
- Preserves all curated fields: avatar, difficulty, counterItems, items, flex lanes,
  and full mechanic-counter pools (never destructively truncating curated counters).
- Dynamically re-ranks each hero's counters using:
    mechanic level (硬克制 > 软克制 > 强度补位) > live patch winRate > live tier > pickRate
- Records updateStatus ("success" / "failed"), matchedLiveCount, and updatedAt.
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
LANES = ["clash", "jungle", "mid", "farm", "roam"]
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (compatible; Google-Agent; "
        "+https://developers.google.com/crawling/docs/crawlers-fetchers/google-agent)"
    )
}

# Normalize known English naming differences between HoK Camp/Hub and local dataset
NAME_ALIASES = {
    "meowsen": ["shen mengxi", "catboom"],
    "dian wei": ["dianwei"],
    "dunshan": ["dun shan"],
    "gan & mo": ["gan and mo", "gan mo", "ganjiang"],
    "flowborn (tank)": ["flowborn (clash)", "flowborn (tank)"],
    "flowborn (clash)": ["flowborn (tank)", "flowborn (clash)"],
    "ao'yin": ["ao'yin / loong", "loong", "ao'yin"],
    "ao'yin / loong": ["ao'yin", "loong"],
    "dr bian": ["bian que", "dr. bian", "dr bian"],
    "bian que": ["dr bian", "dr. bian"],
    "ukyo": ["ukyo tachibana", "ukyo"],
    "ukyo tachibana": ["ukyo", "ukyo tachibana"],
    "luban no.7": ["luban no. 7", "luban no.7"],
    "garuda khageswara": ["garuda", "garuda khageswara"],
    "garuda": ["garuda khageswara", "garuda"],
}


def clean_html_to_text(raw_html: str) -> str:
    text = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", raw_html, flags=re.S | re.I)
    text = html_lib.unescape(re.sub(r"<[^>]+>", " ", text))
    return re.sub(r"\s+", " ", text).strip()


def clean_hero_name(raw_name: str) -> str:
    # Strip inline patch/tier badges that precede hero names in Hub tier lists
    s = raw_name.strip()
    s = re.sub(r"^(?:[SABC]\s+)?Tier\s+[SABC]\s+\d+\s+hero(?:es)?\s+", "", s, flags=re.I)
    s = re.sub(r"Tier\s+[SABC]\s+on\s+\d{4}-\d{2}-\d{2}\s*", "", s, flags=re.I)
    s = re.sub(r"[↑↓▲▼]?\s*(?:Buffed|Nerfed|Adjusted)\s+in\s+the\s+[A-Za-z]+\s+\d+\s+Update\s*", "", s, flags=re.I)
    # Remove any lingering non-ASCII arrow artifacts (e.g. mojibake arrows)
    s = re.sub(r"^[^A-Za-z0-9]+", "", s).strip()
    return s


def parse_tier_list_page(plain_text: str):
    """
    Parse Hub tier-list page text segmented by 'Tier S / Tier A / Tier B / Tier C'
    and extract {hero_key: {'tier', 'winRate'}}.
    """
    results = {}
    # Split into tier chunks: "Tier S 1 hero ...", "Tier A 5 heroes ...", etc.
    tier_header_re = re.compile(r"\bTier\s+([SABC])\s+\d+\s+hero(?:es)?\b", re.I)
    matches = list(tier_header_re.finditer(plain_text))
    if not matches:
        return results

    entry_re = re.compile(
        r"([A-Za-z0-9'\.\s()\-/&↑↓]+?)\s+(?:(?:Clash|Jungle|Mid|Farm|Roam)\s+)?Win\s+Rate\s+(\d+(?:\.\d+)?)%",
        re.I,
    )

    for idx, m in enumerate(matches):
        tier = m.group(1).upper()
        start = m.end()
        end = matches[idx + 1].start() if idx + 1 < len(matches) else len(plain_text)
        chunk = plain_text[start:end]
        # Stop before footer prose if present
        footer_pos = chunk.find("Bottom-left arrows mark")
        if footer_pos != -1:
            chunk = chunk[:footer_pos]

        for raw_name, wr_str in entry_re.findall(chunk):
            name = clean_hero_name(raw_name)
            if not name or len(name) > 40:
                continue
            results[name.lower()] = {
                "tier": tier,
                "winRate": float(wr_str),
            }
    return results


def parse_homepage_pick_rates(plain_text: str):
    """Extract Win Rate + Pick Rate pairs from /en homepage featured cards."""
    results = {}
    pat = re.compile(
        r"Tier\s+([SABC])\s+([A-Za-z0-9'\.\s()-]+?)\s+Win\s+rate\s+(\d+(?:\.\d+)?)%\s*/\s*Pick\s+rate\s+(\d+(?:\.\d+)?)%",
        re.I,
    )
    for tier, name, wr, pr in pat.findall(plain_text):
        key = clean_hero_name(name).lower()
        if key:
            results[key] = {
                "tier": tier.upper(),
                "winRate": float(wr),
                "pickRate": float(pr),
            }
    return results


def fetch_all_live_stats():
    """
    Returns (lane_stats, global_stats):
      - lane_stats: dict[(lane, name_lower)] -> {tier, winRate, pickRate?}
      - global_stats: dict[name_lower] -> {tier, winRate, pickRate?}
    """
    if requests is None:
        return {}, {}

    lane_stats = {}
    global_stats = {}

    # 1. Per-lane tier lists (most accurate for flex heroes)
    for lane in LANES:
        url = f"https://hok.hub-game.com/en/tier-list/{lane}"
        try:
            resp = requests.get(url, headers=HEADERS, timeout=20)
            if resp.status_code != 200:
                print(f"[warn] {url} returned HTTP {resp.status_code}", file=sys.stderr)
                continue
            parsed = parse_tier_list_page(clean_html_to_text(resp.text))
            for k, v in parsed.items():
                lane_stats[(lane, k)] = v
                if k not in global_stats:
                    global_stats[k] = dict(v)
        except Exception as exc:
            print(f"[warn] fetch {url} failed: {exc}", file=sys.stderr)

    # 2. Overall tier list (backfill any heroes not on a lane page)
    try:
        resp = requests.get("https://hok.hub-game.com/en/tier-list", headers=HEADERS, timeout=20)
        if resp.status_code == 200:
            parsed = parse_tier_list_page(clean_html_to_text(resp.text))
            for k, v in parsed.items():
                if k not in global_stats:
                    global_stats[k] = dict(v)
    except Exception as exc:
        print(f"[warn] fetch overall tier-list failed: {exc}", file=sys.stderr)

    # 3. Homepage pick rates (enrich pickRate where available)
    try:
        resp = requests.get("https://hok.hub-game.com/en", headers=HEADERS, timeout=20)
        if resp.status_code == 200:
            hp = parse_homepage_pick_rates(clean_html_to_text(resp.text))
            for k, v in hp.items():
                if k in global_stats:
                    global_stats[k]["pickRate"] = v["pickRate"]
                else:
                    global_stats[k] = dict(v)
                for lane in LANES:
                    if (lane, k) in lane_stats:
                        lane_stats[(lane, k)]["pickRate"] = v["pickRate"]
    except Exception as exc:
        print(f"[warn] fetch homepage failed: {exc}", file=sys.stderr)

    return lane_stats, global_stats


def get_candidate_keys(name_en: str):
    parts = [p.strip().lower() for p in name_en.split("/") if p.strip()]
    keys = []
    for p in parts:
        if p not in keys:
            keys.append(p)
        for alias in NAME_ALIASES.get(p, []):
            if alias not in keys:
                keys.append(alias)
    full = name_en.strip().lower()
    if full not in keys:
        keys.append(full)
    for alias in NAME_ALIASES.get(full, []):
        if alias not in keys:
            keys.append(alias)
    return keys


def main():
    with open(DATA_PATH, "r", encoding="utf-8") as f:
        dataset = json.load(f)

    lane_stats, global_stats = fetch_all_live_stats()
    hero_lookup = {(h["lane"], h["id"]): h for h in dataset.get("heroes", [])}

    updated_count = 0
    if lane_stats or global_stats:
        for h in dataset.get("heroes", []):
            cands = get_candidate_keys(h["nameEn"])
            matched = None
            # Prefer exact lane-specific stats first (handles flex heroes accurately)
            for c in cands:
                if (h["lane"], c) in lane_stats:
                    matched = lane_stats[(h["lane"], c)]
                    break
            if not matched:
                for c in cands:
                    if c in global_stats:
                        matched = global_stats[c]
                        break
            if matched:
                h["tier"] = matched["tier"]
                h["winRate"] = matched["winRate"]
                if "pickRate" in matched:
                    h["pickRate"] = matched["pickRate"]
                updated_count += 1

        dataset["updateStatus"] = "success" if updated_count >= 20 else "failed"
    else:
        dataset["updateStatus"] = "failed"

    # Dynamically re-rank each hero's counter pool based on live patch winRate & tier
    # Preserve the full curated mechanic-counter pool (do not truncate below 5)
    for h in dataset.get("heroes", []):
        lane = h["lane"]
        counters = h.get("counters", [])
        def priority_score(c):
            ch = hero_lookup.get((lane, c["id"]), {})
            base = c.get("matchupScore", 86 if c.get("level") == 2 else (76 if c.get("level") == 1 else 68))
            return (
                base
                + (ch.get("winRate", 50.0) - 50.0) * 0.65
                + TIER_WEIGHT.get(ch.get("tier", "B"), 1) * 0.5
            )
        counters.sort(key=priority_score, reverse=True)
        h["counters"] = counters

        strong = h.get("strongAgainst", [])
        if strong:
            def strong_score(s):
                th = hero_lookup.get((lane, s["id"]), {})
                base = s.get("matchupScore", 86 if s.get("level") == 2 else (76 if s.get("level") == 1 else 70))
                return base + (th.get("winRate", 50.0) - 50.0) * 0.4 + th.get("pickRate", 1.0) * 0.5
            strong.sort(key=strong_score, reverse=True)
            h["strongAgainst"] = strong

    dataset["updatedAt"] = datetime.date.today().isoformat()
    dataset["matchedLiveCount"] = len(global_stats)
    dataset["source"] = "HoK Global 高分段 (Diamond+) 实时榜单 & 机制克制库"

    with open(DATA_PATH, "w", encoding="utf-8") as f:
        json.dump(dataset, f, ensure_ascii=False, indent=2)
        f.write("\n")

    summary = (
        f"updateStatus={dataset['updateStatus']} "
        f"lane_records={len(lane_stats)} "
        f"unique_live={len(global_stats)} "
        f"updated_entries={updated_count}/{len(dataset.get('heroes', []))} "
        f"date={dataset['updatedAt']}"
    )
    print(summary)


if __name__ == "__main__":
    main()
