# Aerostratospheric HRRR forecast

The [`hrrr-forecast.yml`](../.github/workflows/hrrr-forecast.yml) workflow builds the xDataHub forecast maps and the Casey and Olney forecast series every 3 hours. HRRR 48-hour runs are issued every 6 hours. If there is no new complete run, the published data stays unchanged.

Published data: https://raw.githubusercontent.com/Midwest-Stratospheric/msds-data/hrrr-forecast-data/latest.json

The dedicated `hrrr-forecast-data` branch stores the current and previous runs in a single snapshot commit. The workflow records a keepalive on the default branch every 14 days and re-enables its own schedule, helping prevent GitHub from disabling scheduled runs after 60 days without activity.

Powered by [dynamical.org](https://dynamical.org). NOAA NWS NCEP HRRR data processed by dynamical.org from NOAA Open Data Dissemination archives. Licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Cropped and rendered by Aerostratospheric.
