# Architecture and quality design

```mermaid
flowchart LR
  CDC[CDC public aggregate annual JSON] --> R1[Reviewed CDC snapshot]
  WHO[WHO official reports] --> R2[Human-reviewed report CSV]
  R1 --> V[Python validation and aggregation]
  R2 --> V
  V --> DB[(SQLite separate fact tables)]
  DB --> S[SQL views: years, states, report history and latest]
  S --> CSV[CSV and JSON exports]
  CSV --> HTML[Interactive self-contained dashboard]
  CSV --> PBI[Power BI editable report draft]
  A[GitHub Actions] --> T[Build and unit tests]
  A --> C[Source reachability and candidate check]
  C --> H[Human review before updating snapshots]
  H --> R1
  H --> R2
```

## Release criteria

- Source relevance and coverage independently checked.
- CDC national count reconciles; unknown outcome and onset preserved.
- WHO cumulative snapshot totals classified and latest report isolated.
- Repeat build from repository root without dependencies, and verify generated outputs.
- Source check failure is visible; no unreviewed updates published by automation.
- Browser demo operates offline without an account. The native report opened and refreshed in Desktop; representative slicers and all four headline cards were checked. See [review record](review.md).
- The original first draft is preserved in Git history. The reviewed V2 is deployed from main via GitHub Pages.

## Future extensions

Add an event discovery feed for relevant WHO notices, extraction candidates with source evidence and human approval, and additional dated CDC releases as available. Keep candidate discovery separate from official verified counts. Do not train a risk or outbreak forecasting model from this sparse single-event cohort.
