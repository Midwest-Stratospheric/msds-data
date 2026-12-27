# MSDS-Data Health Alert — 2026-12-27

Generated: `2026-12-27T18:03:18Z`
Critical failure: **True**
Status: `missing`

## Reasons
- no ground-weather/daily/2026-12-27.json (and no acceptable yesterday)

## Recent files
2026-12-20, 2026-12-21, 2026-12-22, 2026-12-23, 2026-12-24, 2026-12-25, 2026-12-26

## Recovery

This PR is opened automatically when daily ground-weather JSON is missing or stale.
It is **closed automatically** when Health Monitor reports recovery.

1. Re-run **Daily Ground Weather (Casey IL)**
2. Or ensure UOGW `msds-ground-daily` dual-write token is valid
3. Re-run **MSDS Data Health Monitor**

