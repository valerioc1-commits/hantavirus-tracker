# Power BI report handoff (V2)

The reporting layer is deliberately independent of the old PBIX, which relied on overlapping records. An editable, reviewed four-page Power BI Project is included at [project/Hantavirus.pbip](project/Hantavirus.pbip). Open it in Power BI Desktop and select Refresh to populate the portable embedded CSV model. Native Desktop rendering and representative slicer checks passed on December 23, 2026. See the [review record](../docs/review.md). The standalone browser dashboard is the account-free demo. To regenerate the project from reviewed CSVs, run python powerbi/build_project.py after the data build.

## Import and model

In Power BI Desktop, use **Get data → Text/CSV** and import:

- `data/processed/us_surveillance.csv` as **US Surveillance**. Keep state_fips and onset_period as text, cases as Whole number, and outcome as text. Do not coerce Unknown or Before 1993 to numeric values.
- `data/processed/outbreak_timeline.csv` as **WHO Reports**. Set report dates to Date, counts to Whole number, ratio to decimal, event_id and report_id to text. Confirmed/probable deaths are nullable.
- No relationship between these two independent facts; never add their totals. A separate Date dimension is optional and should use the relevant report date or numeric onset year, not both together.

A state row groups public counts by state/period/outcome; there is no record per individual. Use the DAX file below to create measures. Never SUM WHO cumulative snapshots across dates. Use a single-select report slicer or the latest selected snapshot measure. Display no reporting, not zero, for empty selections where appropriate.

## Four pages

1. **Overview:** separate CDC and WHO cards with dated scope, latest WHO status, source links, and limitations.
2. **U.S. surveillance:** state slicer, period slicer, cases/deaths/unknown outcome/known-outcome ratio cards; onset-year trend (numeric years only); state ranked bars; table for retrospective and unknown onset.
3. **Outbreak explorer:** single report selector, total/confirmed/deaths/deaths-to-all-reported cards, stacked bar classifications, cumulative figures by report date, source-linked report revision table.
4. **Data quality:** aggregate raw and normalized rows, national reconciliation, missing outcome/onset, report coverage and link to source/quality documentation. Show snapshot retrieval dates, not a claimed refresh date.

Colors: navy #102738, teal #087f78, amber #d29a46, accessible contrast with white backgrounds. Use dates and selected denominators beside KPIs. Test each slicer, source URL, report-selection behavior, nulls, and the two independently reconciled totals (890 and 13). Export a screenshot and PDF only after the report is verified. Do not publish identifiable data or a report requiring institutional login as the only portfolio demo.
