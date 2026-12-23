# V2 portfolio release

The reviewed V2 version replaces the early working prototype on main while preserving its original commit history. [Original first draft](https://github.com/valerioc1-commits/hantavirus-tracker/tree/4e45165de46a50a3598fb17a350edddcea2824db).

The deployment is a static GitHub Pages site from main / (root). The root redirects to the interactive dashboard at dashboard/. All calculations and downloadable aggregate exports are embedded, so no account or server-side API is needed for the demo.

Release scope: historical CDC aggregate surveillance through 2023, the five WHO reports for the 2026 MV Hondius event, a reviewed native Power BI project, reproducible Python and SQLite transformations, data dictionaries and documented tests. The Power BI project is not published to a Power BI tenant.

The source-check workflow is read-only and only stages candidate data as an artifact, requiring independent review before changing the public snapshot. It never automatically publishes revised case figures. Reported deaths and cases are descriptive historical counts and do not estimate individual risk.
