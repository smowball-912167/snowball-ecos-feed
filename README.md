# SNOWBALL read-only public data feed

This repository publishes a credential-free JSON snapshot for the SNOWBALL Android app.

## ECOS feed

- Output: `site/ecos/feed.json`
- App transport: raw GitHub file URL (GitHub Pages is not required).
- Collection: scheduled GitHub Actions workflow `Refresh SNOWBALL approved ECOS feed`.
- Required repository secret: `ECOS_API_KEY` (free Korean Bank ECOS API key; never written to files, logs, APK, or feed).
- Optional `ECOS_15_PUBLIC_APPROVED_IDS` is intentionally blank. Do not add sources unless the source-specific redistribution terms have been documented and approved.

The first public trial contains only the five already staged series: Korean base rate, Korean 3-year treasury yield, Korean CPI, Korean PPI, and Korean total exports. The builder validates table, item, cycle, unit, period, history, and freshness. It refuses to publish incomplete or ambiguous data and preserves an existing feed on failure.

## Explicitly not published

KOSPI/KOSDAQ foreign-flow series, customer deposits, credit balance, credit ratio, VKOSPI, semiconductor metrics, and Taiwan exports are not silently included. Each needs its own source definition and documented redistribution permission. The app keeps unavailable indicators unavailable rather than inventing readings.

## Setup

Add an Actions repository secret named `ECOS_API_KEY`, then run the workflow manually once. No paid API is used.