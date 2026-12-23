# Hantavirus Surveillance & Outbreak Intelligence

**V2 | Reviewed portfolio release** | Christine Valerio

A Python + SQLite public-health analytics project separating historical U.S. surveillance from the evolution of a documented international outbreak. The focus is trustworthy data engineering, auditability, and clear reporting rather than a real-time global map or a prediction.

**[Explore the interactive dashboard](https://valerioc1-commits.github.io/hantavirus-tracker/dashboard/)** | [Case study](docs/case-study.md) | [Methods and data dictionary](docs/data-and-methods.md) | [Architecture](docs/architecture.md) | [Review record](docs/review.md) | [Power BI project](powerbi/README.md)

## The problem

First-draft data ingestion combined overlapping reports and used an unrelated CDC endpoint. The version 2 redesign uses verified aggregate public sources, preserves changing case classifications, and makes the reporting cutoff explicit. It never combines CDC national historical figures with WHO event totals.

## What the reviewed snapshot shows

- **United States:** 890 published cases confirmed through 2023, including retrospective records; 799 source aggregate rows normalize to 518 unique state/onset/outcome groups. No individual records.
- **MV Hondius:** five WHO report snapshots, 4 May – 2 July 2026. The final report identifies 13 reported cases (12 confirmed, one probable), three deaths and outbreak containment. This is a historical event, not a current risk assessment.

Official sources: [CDC surveillance summary](https://www.cdc.gov/hantavirus/data-research/cases/index.html) · [WHO final outbreak report](https://www.who.int/emergencies/disease-outbreak-news/item/2026-DON611)

## Reproduce the project

Python 3.11+ required; no third-party packages necessary.

```sh
python scripts/build.py
python powerbi/build_project.py
python -m unittest discover -s tests -v
node tests/test_dashboard.js # optional Node.js logic checks
```

Open `dashboard/index.html` directly in your browser to explore the self-contained, four-section dashboard. It works without a server or login. Source CSVs are included for Power BI Desktop or spreadsheet tools. A reproducible `data/processed/hantavirus.sqlite` is generated locally (not committed). SQL views and dashboard KPIs use separate fact tables.

To check source availability and stage a CDC candidate without altering the verified snapshot:

```sh
python scripts/check_sources.py
```

GitHub Actions is configured to validate the build on branch pushes and pull requests, with weekly candidate-only source checks once enabled on the default branch. A changed or failed source requires review, and no raw or cleaned data is automatically pushed to the repository.

## Repository layout

| Path | Purpose |
|---|---|
| `data/source/` | Reviewed public aggregate source snapshot and WHO report transcription |
| `data/processed/` | Generated normalized facts, summary CSVs and data-quality results |
| `sql/schema.sql` | SQLite facts and analytical views |
| `scripts/` | Deterministic build and non-publishing candidate check |
| `tests/` | Source validation, metric reconciliation and build tests |
| `dashboard/` | Interactive standalone HTML and reusable template |
| `powerbi/` | Editable four-page Power BI project, model instructions, DAX measures and report theme |
| `docs/` | Data dictionary, architecture, limitations and review plan |

## Portfolio and project status

- [x] Verified data sources, snapshot, validation and reconciliation
- [x] Separate SQL tables, report revision handling and reproducible exports
- [x] Interactive browser dashboard and verified native four-page Power BI project
- [x] Branch CI and source-check configuration
- [x] Native Power BI Desktop rendering and representative interaction verification
- [x] Standalone dashboard browser review and logic tests
- GitHub Pages public demo: [dashboard](https://valerioc1-commits.github.io/hantavirus-tracker/dashboard/) (served from main).

V2 is the reviewed portfolio release. The [original first draft](https://github.com/valerioc1-commits/hantavirus-tracker/tree/4e45165de46a50a3598fb17a350edddcea2824db) remains in Git history. See the [release notes](docs/release.md). Not an official public health system, clinical tool or live alert service. No patient-level information or individual risk predictions.
