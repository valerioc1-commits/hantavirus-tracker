# Portfolio case study: Evidence-first public health surveillance

## Context
The first prototype explored automated collection of official outbreak reports, but source assumptions and repeated cumulative totals made the displayed counts unreliable. V2 asks: **How can an analyst demonstrate transparent surveillance from unevenly published sources without exaggerating coverage or double-counting revisions?**

## Approach
1. Replaced the unrelated API with CDC's actual public aggregate annual hantavirus dataset and cross-checked it against the national published count.
2. Transcribed five WHO outbreak reports with separate case classifications, reporting cutoffs, status and citations.
3. Built separate SQLite fact tables, deterministic Python transformations, validation tests and analytical views.
4. Created an interactive, account-free browser dashboard, Power BI-ready CSVs and generated a portable four-page Power BI project draft.
5. Configured CI and candidate-only source checks so that an upstream change cannot silently alter reviewed portfolio figures.

## Results
CDC's 799 aggregate source rows represent 890 cases; grouping preserves those counts in 518 unique state/onset/outcome combinations. The original WHO snapshot captured a single early report twice and conflated overlapping totals. The corrected timeline preserves each official revision; the last report shows 13 total reported cases, 12 confirmed and three deaths. The July 2 report documents outbreak containment.

## What this demonstrates
Source selection and reconciliation, dimensional modeling, Python, SQL, reproducibility, defensive data quality, version control and responsible analytical communication. The dashboard explicitly distinguishes missing from zero and historical counts from current risk. It does not claim to be a live global surveillance tool.

## Limits and next steps
Only published aggregate data and a single documented WHO event are modeled. Publication lag, evolving case definitions and missing outcomes constrain inference. The native Power BI report was opened and refreshed; representative filters and all four pages were verified. Final browser presentation and public deployment remain the next review milestones; NLP extraction is a potential human-reviewed enhancement, not a published or validated feature. No forecast or clinical use is claimed.
