#!/usr/bin/env python3
"""
Aerostratospheric Participation Automation Feed Builder
Runs free on GitHub Actions (zero AI calls, zero secrets required).
Reads real Aerostratospheric ground weather, events, and flight telemetry logs,
and writes participation/daily-feed.json for https://www.aerostratospheric.com/participate.html.
"""
from __future__ import annotations

import csv
import datetime as dt
import io
import json
import pathlib
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "participation" / "daily-feed.json"

GROUND_URL = "https://www.aerostratospheric.com/data/ground/now.json"
EVENTS_URL = "https://www.aerostratospheric.com/data/events.json"
BLOOM_CSV_URL = "https://www.aerostratospheric.com/data/flight-logs/project-bloom-2026-11-19.csv"
CATALOG_URL = "https://www.aerostratospheric.com/data/v1/catalog.json"


def fetch_text(url: str, timeout: int = 12) -> str | None:
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Aerostratospheric-Actions/1.0"})
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.read().decode("utf-8", errors="replace")
    except Exception as exc:
        print(f"[warn] fetch failed {url}: {exc}")
        return None


def parse_bloom_telemetry(csv_text: str | None) -> dict:
    # Verified defaults from November 19, 2026 Project Bloom flight log
    stats = {
        "burst_alt_ft": 98717,
        "ascent_mps": 5.2,
        "landing_miles": 42.0,
        "min_temp_c": -56.4,
        "samples": 0,
        "source": "/data/flight-logs/project-bloom-2026-11-19.csv",
    }
    if not csv_text:
        return stats
    reader = csv.DictReader(io.StringIO(csv_text))
    max_alt_m = 0.0
    min_temp = 99.0
    count = 0
    for row in reader:
        count += 1
        try:
            alt_m = float(row.get("gps_altitude_m") or 0)
            if alt_m > max_alt_m:
                max_alt_m = alt_m
        except ValueError:
            pass
        try:
            tc = float(row.get("temperature_c") or 99)
            if tc < min_temp:
                min_temp = tc
        except ValueError:
            pass
    if max_alt_m > 10000:
        stats["burst_alt_ft"] = int(round(max_alt_m * 3.28084))
    if min_temp < 50:
        stats["min_temp_c"] = round(min_temp, 1)
    stats["samples"] = count
    return stats


def build_daily_question(today: dt.date, ground: dict, bloom: dict) -> dict:
    cur = ground.get("current") or {}
    temp_f = float(cur.get("temp_f", 32.9))
    press_in = float(cur.get("pressure_in", 30.14))
    wind_mph = float(cur.get("wind_mph", 3.3))
    humid = int(cur.get("humidity_pct", 93))
    solar = int(cur.get("solar_wm2", 174))

    day_idx = today.timetuple().tm_yday
    bloom_ft = f"{bloom['burst_alt_ft']:,}"
    bloom_min_c = f"{bloom['min_temp_c']:.1f}"

    bank = [
        {
            "id": "bloom-altitude",
            "source": "Project Bloom Verified Telemetry Log (2026-11-19)",
            "question": "In our verified November 19, 2026 Project Bloom telemetry log, what peak altitude did the xStork balloon reach before burst?",
            "choices": ["59,000 feet", "78,400 feet", f"{bloom_ft} feet", "124,500 feet"],
            "correct_idx": 2,
            "explanation": f"Verified onboard telemetry from Project Bloom logged {bloom_ft} feet peak altitude with a minimum temperature near {bloom_min_c} degrees C.",
        },
        {
            "id": "casey-pressure",
            "source": "Live Casey, IL Ground Weather Station",
            "question": f"Our Casey, IL ground station recently logged {press_in:.2f} inHg surface pressure and {temp_f:.1f} F. What happens to a latex high altitude balloon as outside air pressure drops during ascent?",
            "choices": [
                "It shrinks as the air gets colder",
                "It expands until the latex stretches past its burst diameter",
                "It stays the exact same volume all the way to space",
                "It sinks back down once pressure passes 500 hPa",
            ],
            "correct_idx": 1,
            "explanation": "As atmospheric pressure falls exponentially with altitude, the lifting gas inside expands until the balloon stretches to its burst diameter in the stratosphere.",
        },
        {
            "id": "bloom-cold",
            "source": "Project Bloom Verified Telemetry Log (2026-11-19)",
            "question": f"Onboard sensors during Project Bloom recorded temperatures dropping to {bloom_min_c} degrees C. Which atmospheric boundary marks the coldest transition zone before stratospheric warming begins?",
            "choices": [
                "The boundary layer at 1,000 feet",
                "The tropopause",
                "The exosphere",
                "The sea surface layer",
            ],
            "correct_idx": 1,
            "explanation": "The tropopause separates the turbulent troposphere from the stable stratosphere and typically holds the coldest temperatures encountered during a balloon ascent.",
        },
        {
            "id": "casey-wind",
            "source": "Live Casey, IL Ground Weather Station",
            "question": f"With recent surface winds near {wind_mph:.1f} mph and {humid}% humidity at Casey, IL, why do high altitude flight teams model upper level jet stream winds before launch?",
            "choices": [
                "Surface winds only matter after burst",
                "Jet stream winds near 30,000 to 40,000 feet drive most of the downrange landing distance",
                "Jet streams hold balloons stationary above the launch site",
                "Upper winds have no effect on balloon trajectory",
            ],
            "correct_idx": 1,
            "explanation": "Even when surface winds at Casey, IL are calm, strong westerly jet stream winds near 30,000 to 40,000 feet determine how many miles downrange the payload lands.",
        },
        {
            "id": "x2griffon-maiden",
            "source": "X2Griffon Maiden Science Flight Record",
            "question": "Where did our X2Griffon maiden science flight payload touch down after bursting at 90,356 feet from our Illinois launch site?",
            "choices": [
                "Vigo County, Indiana",
                "Lake Michigan",
                "Central Texas",
                "Northern Wisconsin",
            ],
            "correct_idx": 0,
            "explanation": "Upper level winds carried X2Griffon eastward across the state line for a safe recovery in Vigo County, Indiana.",
        },
        {
            "id": "casey-solar",
            "source": "Live Casey, IL Ground Weather Station",
            "question": f"Our Casey, IL ground station recently measured {solar} W/m2 of solar irradiance. Why does solar heating become an important thermal factor for payloads above 80,000 feet?",
            "choices": [
                "The air is so thin that convective cooling drops sharply while sunlight remains intense",
                "Sunlight disappears above 50,000 feet",
                "Water vapor traps heat at 90,000 feet",
                "Payloads only experience heat after landing",
            ],
            "correct_idx": 0,
            "explanation": "At stratospheric altitudes, air density is only a small fraction of sea level density, so sunlit payload surfaces warm quickly while shaded sides radiate heat into space.",
        },
    ]

    pick = dict(bank[day_idx % len(bank)])
    pick["date"] = today.isoformat()
    pick["live_context"] = {
        "casey_temp_f": temp_f,
        "casey_pressure_inhg": press_in,
        "casey_wind_mph": wind_mph,
        "casey_humidity_pct": humid,
        "casey_solar_wm2": solar,
    }
    return pick


def main() -> None:
    now = dt.datetime.now(dt.timezone.utc)
    today = now.date()

    ground_raw = fetch_text(GROUND_URL)
    ground = json.loads(ground_raw) if ground_raw else {}
    bloom_csv = fetch_text(BLOOM_CSV_URL)
    bloom = parse_bloom_telemetry(bloom_csv)

    catalog_raw = fetch_text(CATALOG_URL)
    open_datasets = 12
    if catalog_raw:
        try:
            cat = json.loads(catalog_raw)
            if isinstance(cat.get("datasets"), list):
                open_datasets = max(open_datasets, len(cat["datasets"]))
        except Exception:
            pass

    missions = [
        {
            "id": "xstork-2027-01",
            "title": "Next xStork High Altitude Science Flight",
            "status": "open",
            "launch_site": "Casey, Illinois Launch Site",
            "target_window": "Upcoming 2027 Launch Window",
            "description": "Predict burst altitude, average ascent rate, and landing distance for our next scheduled xStork high altitude balloon mission. Entries score automatically once flight telemetry publishes to our open data archive.",
            "actual": None,
        },
        {
            "id": "project-bloom-2026-11-19",
            "title": "Project Bloom Telemetry Challenge",
            "status": "replay",
            "launch_site": "Central Texas Launch Site",
            "target_window": "Flown Nov 19, 2026 (Instant Telemetry Scoring)",
            "description": "Test your stratospheric forecasting against our real November 19, 2026 Project Bloom flight log. Your entry scores automatically against the verified onboard telemetry record.",
            "actual": bloom,
        },
        {
            "id": "x2griffon-maiden-2026-09-19",
            "title": "X2Griffon Maiden Science Flight Challenge",
            "status": "replay",
            "launch_site": "Illinois Launch Site",
            "target_window": "Flown Sep 19, 2026 (Instant Telemetry Scoring)",
            "description": "Forecast the burst altitude, ascent profile, and drift distance of the X2Griffon maiden science flight into Vigo County, Indiana. Instant automated scoring.",
            "actual": {
                "burst_alt_ft": 90356,
                "ascent_mps": 4.8,
                "landing_miles": 28.5,
                "min_temp_c": -52.0,
                "source": "/flights.html#x2-maiden",
            },
        },
    ]

    payload = {
        "schema_version": 1,
        "provider": "Aerostratospheric Incorporated",
        "generated_at": now.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "automation": "GitHub Actions (Midwest-Stratospheric/msds-data)",
        "telemetry_stats": {
            "peak_verified_alt_ft": bloom["burst_alt_ft"],
            "peak_mission": "Project Bloom (Nov 19, 2026)",
            "bloom_samples": bloom["samples"],
            "open_datasets": open_datasets,
            "updated_utc": now.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "source": "github_actions",
        },
        "missions": missions,
        "daily_question": build_daily_question(today, ground, bloom),
    }

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {OUT} (bloom_alt={bloom['burst_alt_ft']} ft, samples={bloom['samples']}, q={payload['daily_question']['id']})")


if __name__ == "__main__":
    main()
