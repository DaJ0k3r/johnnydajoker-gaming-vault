#!/usr/bin/env python3
"""Read-only MADHOUSE 6 verification and first-load asset audit.

Never changes game statuses: HTTP success and a working landing page do not
prove that a game is playable. Human gameplay tests remain authoritative.
"""
import json
import argparse
import re
from collections import Counter, defaultdict
from urllib.parse import urlsplit, urlunsplit
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
raw = (ROOT / "data/catalog.js").read_text(encoding="utf-8")
games = json.loads(raw.split("window.VAULT_CATALOG =", 1)[1].strip().removesuffix(";"))
html = (ROOT / "index.html").read_text(encoding="utf-8")
flags = []
evidence = Counter()
urls = defaultdict(list)
today = date.today()
for game in games:
    status = game.get("status", "")
    notes = " ".join(str(game.get(k) or "") for k in ("notes", "description"))
    record = {"id": game.get("id"), "title": game.get("title")}
    try:
        u = urlsplit(game.get("url") or "")
        # Keep query and fragment; they may select different browser games.
        if u.scheme in ("http", "https") and u.netloc:
            key = urlunsplit((u.scheme.lower(), u.netloc.lower(), u.path.rstrip("/") or "/", u.query, u.fragment))
        elif not u.scheme and not u.netloc and u.path:
            key = urlunsplit(("", "", u.path, u.query, u.fragment))
        else:
            raise ValueError("unsupported or missing URL")
        urls[key].append(record)
    except ValueError:
        flags.append({**record, "reason": "Invalid or unsupported URL"})
    if status != "verified":
        continue
    if game.get("type") == "RESOURCE":
        level = "resource_destination"
    elif re.search(r"successful gameplay on source site", notes, re.I):
        level = "source_site_gameplay_reported"
    elif re.search(r"tested and playable|confirmed successful gameplay|confirmed testing both Arcade and Career", notes, re.I):
        level = "gameplay_reported"
    else:
        level = "destination_or_limited_evidence"
        flags.append({**record, "reason": "Gameplay not established; retain destination-only label", "notes": notes[:240]})
    evidence[level] += 1
    try:
        checked = date.fromisoformat(game.get("lastChecked") or "")
        age = (today - checked).days
        if age < 0 or age > 30:
            flags.append({**record, "reason": "Check date in future" if age < 0 else "Check older than 30 days; retest requested", "ageDays": age})
    except (ValueError, TypeError):
        flags.append({**record, "reason": "Verified entry missing valid lastChecked"})
duplicate_urls = [{"url": url, "entries": entries} for url, entries in sorted(urls.items()) if len(entries) > 1]
assets = []
for path in ROOT.iterdir():
    if path.suffix.lower() in {".png", ".jpg", ".jpeg", ".webp", ".mp4"} and path.is_file():
        assets.append({"name": path.name, "bytes": path.stat().st_size})
assets.sort(key=lambda x: x["bytes"], reverse=True)
report = {
    "catalogueCount": len(games),
    "statusCounts": dict(Counter(g.get("status", "missing") for g in games)),
    "typeCounts": dict(Counter(g.get("type", "missing") for g in games)),
    "verifiedEvidenceCounts": dict(evidence),
    "duplicateUrls": duplicate_urls,
    "verificationReview": flags,
    "largestRootAssets": assets[:20],
    "performanceReview": [
        "Review large image/video assets for responsive variants and lazy loading",
        "Measure mobile LCP, CLS and INP in a real browser before claiming improvement",
        "Check that cinematic intro assets are not fetched for returning visitors",
    ],
    "safety": "Read-only report. No catalogue badges, live files or deployment changed."
}
parser = argparse.ArgumentParser(description="Read-only catalogue verification audit")
parser.add_argument("--output", default="madhouse-6-audit.json", help="Report path")
args = parser.parse_args()
out = Path(args.output)
out.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
print(f"Catalogue: {len(games)} | review flags: {len(flags)} | largest assets: {len(assets[:20])}")
for flag in flags[:30]:
    print(f"REVIEW {flag['id']}: {flag['title']} — {flag['reason']}")
print(f"Report: {out}")
