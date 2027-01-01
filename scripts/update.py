"""Collect public data and redraw the desk. Usage: python3 update.py <out.svg>

Standard library only. Everything it reads is public: the owner's public repositories,
their own commits there, and the weather (Open-Meteo, no key). If a source does not
answer, nothing is written and the last drawing stays up.
"""
import json
import math
import os
import sys
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

from room import draw

USER = os.environ.get("GITHUB_REPOSITORY_OWNER", "thaleoo")
LATITUDE, LONGITUDE = 4.65, -74.08            # Bogotá: whose weather is in the window
ZONE = timezone(timedelta(hours=-5))
NOT_BOOKS = {"CSS", "SCSS", "HTML", "Dockerfile", "Makefile", "Batchfile", "PowerShell", "Inno Setup", "NSIS", "Ruby",
             "Jupyter Notebook", "Procfile", "Just"}


def get(url, github=False):
    head = {"User-Agent": "pixel-desk"}
    if github:
        head["Accept"] = "application/vnd.github+json"
        if os.environ.get("GITHUB_TOKEN"):
            head["Authorization"] = "Bearer " + os.environ["GITHUB_TOKEN"]
    with urllib.request.urlopen(urllib.request.Request(url, headers=head), timeout=20) as r:
        return json.load(r)


def by_owner(c):
    """The owner's commit, also when its e-mail is not linked to the account."""
    if c.get("author"):
        return c["author"].get("login", "").lower() == USER.lower()
    return c["commit"]["author"]["name"].lower() == USER.lower()


def from_github():
    api = "https://api.github.com"
    repos = [r for r in get(f"{api}/users/{USER}/repos?type=owner&sort=pushed&per_page=100", True)
             if not (r["private"] or r["fork"] or r["name"].lower() == USER.lower())]
    log, size = [], {}
    for i, r in enumerate(repos):
        for lang, n in get(r["languages_url"], True).items():
            if lang not in NOT_BOOKS:
                size[lang] = size.get(lang, 0) + n
        if i >= 12 or not r["size"]:
            continue
        found = get(f"{api}/repos/{USER}/{urllib.parse.quote(r['name'])}/commits?per_page=60", True)
        mine = [c for c in found if by_owner(c) and len(c["parents"]) < 2
                and c["commit"]["message"].strip().lower() != "initial commit"][:2]      # two per repository
        for c in mine:
            when = datetime.fromisoformat(c["commit"]["author"]["date"].replace("Z", "+00:00")).astimezone(ZONE)
            log.append((when, {"repo": r["name"], "date": f"{when.day} {when:%b}".lower(),
                               "message": c["commit"]["message"].split("\n")[0]}))
    if not log:
        raise ValueError("no commits found")
    log.sort(key=lambda p: p[0], reverse=True)
    return [e for _, e in log[:8]], sorted(size.items(), key=lambda p: -p[1])[:6]


def sky_of(code, cloud):
    if code in (45, 48):
        return "fog"
    if code in (71, 73, 75, 77, 85, 86):
        return "snow"
    if code >= 95:
        return "storm"
    if code >= 51:
        return "rain"
    return "clear" if cloud < 20 else "partly" if cloud < 75 else "cloudy"


def from_weather():
    q = urllib.parse.urlencode({
        "latitude": LATITUDE, "longitude": LONGITUDE, "timezone": "auto", "forecast_days": 1,
        "current": "weather_code,cloud_cover", "daily": "sunrise,sunset"})
    w = get(f"https://api.open-meteo.com/v1/forecast?{q}")
    now = datetime.now(timezone.utc) + timedelta(seconds=w["utc_offset_seconds"])
    minute = lambda s: int(s[11:13]) * 60 + int(s[14:16])
    rise, sets = minute(w["daily"]["sunrise"][0]), minute(w["daily"]["sunset"][0])
    sky = sky_of(int(w["current"]["weather_code"]), w["current"]["cloud_cover"])
    return {"sky": sky, **sun(now.hour * 60 + now.minute, rise, sets), "moon": moon(datetime.now(timezone.utc))}


def sun(m, rise, sets):
    """Part of the day, and how far across the window the sun or the moon has come."""
    if min(abs(m - rise), abs(m - sets)) <= 35:
        phase = "gold"
    else:
        phase = "day" if rise < m < sets else "night"
    if phase == "night":
        arc = ((m - sets) % 1440) / (1440 - (sets - rise))
    else:
        arc = (m - rise) / (sets - rise)
    return {"phase": phase, "arc": min(0.97, max(0.03, arc)), "asleep": m >= 23 * 60 or m < 7 * 60}


def moon(t):
    """0 new, 0.25 first quarter, 0.5 full, 0.75 last quarter."""
    new = datetime(2000, 1, 6, 18, 14, tzinfo=timezone.utc)
    return math.fmod((t - new).total_seconds() / 86400, 29.530588853) / 29.530588853


if __name__ == "__main__":
    try:
        log, langs = from_github()
        data = {"label": "Thaleo's desk in pixel art: books, a Lorenz print, a monitor with git log, and mimo",
                "log": log, "languages": langs, **from_weather()}
    except (OSError, ValueError, KeyError, IndexError) as e:
        print(f"::warning::Kept the last drawing: {type(e).__name__}: {e}")
        sys.exit(0)
    out = Path(sys.argv[1])
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(draw(data))
    print(data["phase"], data["sky"], len(log), "commits,", ", ".join(n for n, _ in langs))
