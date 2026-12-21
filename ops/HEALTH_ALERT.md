# MSDS-Data Health Alert — 2026-12-21

Generated: `2026-12-21T21:02:52Z`
Critical failure: **True**
Status: `missing`

## Reasons
- no ground-weather/daily/2026-12-21.json (and no acceptable yesterday)

## Recent files
2026-12-14, 2026-12-15, 2026-12-16, 2026-12-17, 2026-12-18, 2026-12-19, 2026-12-20

## Recovery

This PR is opened automatically when daily ground-weather JSON is missing or stale.
It is **closed automatically** when Health Monitor reports recovery.

1. Re-run **Daily Ground Weather (Casey IL)**
2. Or ensure UOGW `msds-ground-daily` dual-write token is valid
3. Re-run **MSDS Data Health Monitor**

