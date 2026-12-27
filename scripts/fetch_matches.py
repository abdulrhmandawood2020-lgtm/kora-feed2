#!/usr/bin/env python3
"""Fetch Arabic football fixtures/results and write data/matches.json.

Source: Tifo open API (https://tifo.elyoxe.com) - attribution is kept in the
output and must stay visible wherever the data is displayed.
Watch links point only to official rights-holder platforms.
"""
import gzip
import json
import re
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

MAKKAH = ZoneInfo("Asia/Riyadh")
BASE = "https://tifo.elyoxe.com/v1"

# Official rights-holder platform per competition id (same map as the blog).
CHANNELS = {
    47: ("beIN SPORTS", "https://connect.bein.com/"),
    87: ("beIN SPORTS", "https://connect.bein.com/"),
    55: ("beIN SPORTS", "https://connect.bein.com/"),
    54: ("beIN SPORTS", "https://connect.bein.com/"),
    53: ("beIN SPORTS", "https://connect.bein.com/"),
    42: ("beIN SPORTS", "https://connect.bein.com/"),
    73: ("beIN SPORTS", "https://connect.bein.com/"),
    525: ("beIN SPORTS / الكأس", "https://connect.bein.com/"),
    536: ("ثمانية", "https://thmanyah.com/"),
    10074: ("ثمانية", "https://thmanyah.com/"),
    9942: ("ثمانية", "https://thmanyah.com/"),
    519: ("ON Sport", "https://play.google.com/store/apps/details?id=com.clicks.onSportsKora"),
    530: ("الرياضية المغربية — بث مباشر SNRT Live (مفتوحة)", "https://snrtlive.ma/"),
    535: ("قنوات الكأس", "https://www.alkass.net/"),
    538: ("أبوظبي الرياضية", "https://adtv.ae/"),
    516: ("التلفزيون الجزائري", "https://www.entv.dz/"),
    544: ("الوطنية / Diwan Sport", "https://www.watania1.tn/"),
    524: ("العراقية الرياضية (مفتوحة)", "https://imn.iq/"),
}

NAME_CHANNELS = [
    (r"عمان|عُمان", ("عمان الرياضية (مفتوحة)", "https://tv.om/")),
    (r"الكويت", ("الكويت الرياضية (مفتوحة)", "https://media.gov.kw/")),
    (r"الأردن|الأردني", ("الأردن الرياضية (مفتوحة)", "https://www.jrtv.jo/")),
    (r"قطر|القطري", ("قنوات الكأس", "https://www.alkass.net/")),
    (r"العراق", ("العراقية الرياضية (مفتوحة)", "https://imn.iq/")),
    (r"البحرين", ("البحرين الرياضية (مفتوحة)", "https://www.mia.gov.bh/")),
]


def fetch_json(url):
    req = urllib.request.Request(
        url,
        headers={"User-Agent": "kortna-live-matches/1.0", "Accept-Encoding": "gzip"},
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        raw = resp.read()
        if resp.headers.get("Content-Encoding") == "gzip" or raw[:2] == b"\x1f\x8b":
            raw = gzip.decompress(raw)
        return json.loads(raw.decode("utf-8"))


def channel_for(match):
    if match.get("comp") in CHANNELS:
        return CHANNELS[match["comp"]]
    name = match.get("comp_name_ar") or ""
    for pattern, channel in NAME_CHANNELS:
        if re.search(pattern, name):
            return channel
    return ("القناة الرسمية", "https://kortna-live.pages.dev")


def league_priority(name):
    if re.search(r"الإسباني|الاسباني|لا ليغا|الليغا", name or ""):
        return 0
    if re.search(r"الإنجليزي|الانجليزي|البريميرليغ", name or ""):
        return 1
    if re.search(r"أبطال أوروبا|ابطال اوروبا", name or ""):
        return 2
    return 3


def normalize(match, day_key, streams):
    channel_name, channel_url = channel_for(match)
    url = channel_url
    stream = (streams or {}).get(str(match.get("id"))) or (streams or {}).get(match.get("id"))
    if stream:
        url = stream if isinstance(stream, str) else stream.get("url") or stream.get("link") or url
    kickoff = datetime.fromisoformat(match["kickoff_utc"].replace("Z", "+00:00"))
    status_raw = match.get("status")
    status = "live" if status_raw in ("live", "ht") else "ended" if status_raw == "finished" else "upcoming"
    score = match.get("score") or {}
    return {
        "id": match.get("id"),
        "league": match.get("comp_name_ar") or "",
        "home": (match.get("home") or {}).get("name_ar") or "",
        "away": (match.get("away") or {}).get("name_ar") or "",
        "homeLogo": (match.get("home") or {}).get("logo") or "",
        "awayLogo": (match.get("away") or {}).get("logo") or "",
        "time": kickoff.astimezone(MAKKAH).strftime("%H:%M"),
        "kickoffUtc": match["kickoff_utc"],
        "status": status,
        "score": f"{score.get('home')} - {score.get('away')}" if score else "VS",
        "minute": match.get("minute") if status == "live" and match.get("minute") != "HT" else "",
        "channel": channel_name,
        "watchUrl": url,
        "day": day_key,
    }


def main():
    now_makkah = datetime.now(MAKKAH)
    targets = {
        "yesterday": (now_makkah - timedelta(days=1)).strftime("%Y%m%d"),
        "today": now_makkah.strftime("%Y%m%d"),
        "tomorrow": (now_makkah + timedelta(days=1)).strftime("%Y%m%d"),
    }
    # Tifo day files use UAE dates; a 23:00 Makkah match lands in the next file.
    file_dates = sorted(set(targets.values()) | {(now_makkah + timedelta(days=2)).strftime("%Y%m%d")})

    matches_by_id = {}
    for date in file_dates:
        try:
            data = fetch_json(f"{BASE}/day/{date}.json")
        except Exception as exc:  # keep going with the other days
            print(f"warning: day {date} failed: {exc}")
            continue
        for match in data.get("matches") or []:
            matches_by_id.setdefault(match.get("id"), match)

    streams = {}
    try:
        streams_data = fetch_json(f"{BASE}/streams.json")
        if isinstance(streams_data.get("matches"), dict):
            streams = streams_data["matches"]
    except Exception as exc:
        print(f"warning: streams failed: {exc}")

    days = {"yesterday": [], "today": [], "tomorrow": []}
    for match in matches_by_id.values():
        kickoff = datetime.fromisoformat(match["kickoff_utc"].replace("Z", "+00:00"))
        makkah_day = kickoff.astimezone(MAKKAH).strftime("%Y%m%d")
        day_key = next((k for k, v in targets.items() if v == makkah_day), None)
        if day_key:
            days[day_key].append(normalize(match, day_key, streams))

    for day_matches in days.values():
        day_matches.sort(key=lambda m: (league_priority(m["league"]), m["kickoffUtc"]))

    total = sum(len(v) for v in days.values())
    if total < 3:
        raise SystemExit(f"refusing to overwrite good data with only {total} matches")

    output = {
        "updatedAtUtc": datetime.now(timezone.utc).isoformat(),
        "updatedAtMakkah": now_makkah.strftime("%Y-%m-%d %H:%M"),
        "timezone": "Asia/Riyadh",
        "source": "تيفو",
        "sourceUrl": "https://tifo.elyoxe.com",
        "note": "المواعيد والنتائج بتوقيت مكة. زر المشاهدة يفتح منصة القناة الرسمية صاحبة الحقوق.",
        "days": days,
    }
    root = Path(__file__).resolve().parent.parent
    out_path = root / "data" / "matches.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(output, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    # Flat array at the repo root too, for simple Blogger widgets.
    flat = []
    for day_key, offset in (("yesterday", -1), ("today", 0), ("tomorrow", 1)):
        for match in days[day_key]:
            flat.append({**match, "dayOffset": offset})
    (root / "matches.json").write_text(
        json.dumps(flat, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(f"wrote {out_path} with {total} matches "
          f"(yesterday={len(days['yesterday'])}, today={len(days['today'])}, tomorrow={len(days['tomorrow'])})")


if __name__ == "__main__":
    main()
