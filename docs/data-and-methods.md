# Data and methods

## Two distinct fact tables

**CDC historical surveillance:** public [CDC surveillance summary](https://www.cdc.gov/hantavirus/data-research/cases/index.html) and its linked [public visualization](https://gis.cdc.gov/grasp/HantaviruscaseView/index.html). The reproducible snapshot is the map's [public annual aggregate endpoint](https://gis.cdc.gov/HantavirusCaseViewAPI/GetData_JSON_ByYear?appVersion=Public), retrieved on 2026-12-23. This is not an individual line list. The map reports cases confirmed through 2023, including retrospective cases with onset before 1993. Surveillance and reporting definitions changed in 2015 to include non-pulmonary infections. Retrospective and unknown onset are kept separate from numeric calendar years. Counts are not incidence rates, risk estimates or case forecasts.

The upstream snapshot has 799 aggregate rows (some share state/period/outcome keys), representing 890 cases. Group and sum the counts on StateFIPS, IllnessOnsetYear, and Outcome to get 518 unique groups. Do not discard repeated keys as duplicates: doing so loses published cases. The total reconciles to CDC's published 890 cases, including 576 alive, 309 recorded dead, 5 unknown outcomes. Of these, 31 have onset before 1993 and 2 have unknown onset. Do not synthesize zeros for unlisted areas; show no published records instead. The CDC map documents five presumed exposures outside the United States; reporting geography is not necessarily exposure location.

**WHO outbreak timeline:** five [Disease Outbreak News](https://www.who.int/emergencies/disease-outbreak-news) reports associated with MV Hondius, individually reviewed, manually transcribed into `data/source/who_outbreak_reports.csv`. The total is the sum of confirmed, probable, suspected and inconclusive classifications as defined in each report. Deaths are across all reported case classifications. The May 4 report's death breakdown is blank; do not assign deaths to confirmed cases without evidence. Report dates and as-of dates are distinct. The 28 May update reports totals as of 27 May, including a removed inconclusive result. The 2 July update confirmed containment and reclassified one probable case. Never sum these cumulative snapshots. No automatic NLP extraction into production; candidate updates require manual review. The final report reports 13 total, 12 confirmed, one probable, and three deaths. The source's rounded death ratio is 23%; the dashboard computes 3 / 13 = 23.1%.

## Data dictionary

| Field | Definition |
|---|---|
| state_fips | Two-character CDC geographic code; mapped to state/reporting area name. |
| onset_period | Year of illness onset, Before 1993, or Unknown. |
| outcome | Alive, Dead, Unknown as published. |
| cases | Aggregate count in a unique state/period/outcome group. |
| event_id, report_id | Stable outbreak and report identifiers. |
| published_date, as_of_date | Publication date and cutoff date reported by WHO. |
| confirmed, probable, suspected, inconclusive | Mutually exclusive case classifications for the given report snapshot. |
| reported_deaths | Deaths across all reported case classifications. |
| confirmed_deaths, probable_deaths | Death classification if explicitly available; null otherwise. |
| total_reported | Sum of four case classifications at a single reporting cutoff. |
| reported_death_ratio_pct | Reported deaths divided by total reported cases in that snapshot. |
| status, revision_note, source_url | Reported status, short paraphrase of revision, official source URL. |

## Pipeline and governance

Raw aggregate JSON → schema validation → aggregate duplicate keys → load SQLite constrained facts → SQL views → export CSV and JSON → generate static accessible HTML. WHO curated CSV → classification validation → same database in separate table. No shared denominator or joins between the two facts.

The snapshot hash, row count, reconciled case total, classification consistency and report uniqueness must pass before building. Weekly scheduled source checks (eligible only when workflow is active on the default branch) write a candidate file and evidence artifact; a changed aggregate or failed source returns nonzero and must be investigated. WHO checks are reachability only; they do not prove unchanged content or discover every new report. A new WHO report or source revision must be independently verified before updating curated rows. Keep historical revisions. Update metadata, tests, and commit regenerated outputs after review. Source availability and publication latency are not guaranteed.

No individual records or health advice; use aggregate summaries, no county or individual exposure mapping. This project is educational and not an official tracker. Code MIT; source data subject to publisher terms and attribution.
