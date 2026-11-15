# Mainer Special — NHL data collector

A minimal, on-demand NHL data pipeline. **No sportsbook recommendations are produced by this repository.**

## First run

1. Open **Actions → Build NHL Data → Run workflow**.
2. Leave the season at `2026` (2026–27), and run.
3. Inspect the job logs, especially **Audit freshness, tactical metrics and coverage**.
4. Download the **mainer-dashboard-offline** workflow artifact, unzip it and open `Mainer_Special_Data_Observatory.html` in your browser. It includes the private snapshot and works without network requests.
5. The workflow also commits `data/latest.json` and `data/audit.json` to the default branch after validation.

The workflow is **manual-only** until validated. A scheduled trigger can be added later.

## Sources

- Skater and goalie game logs: [xtheredshirtx/fanduel-player-data](https://github.com/xtheredshirtx/fanduel-player-data/tree/main/NHL/csv). Discover filenames from the GitHub directory listing; never guess the release date.
- Team 5v5 records: [MoneyPuck](https://moneypuck.com/data.htm), `/moneypuck/playerData/teamGameByGame/{season}/regular/{team}.csv`.

**Attribution:** MoneyPuck.com data is used under its stated noncommercial data terms. This repository is intended for personal research, not commercial redistribution.

## Data-quality rules

- Keep source URLs, retrieval timestamps, and latest observed game dates.
- Player L10 requires ten actual game appearances; missing history yields null.
- Individual points = goals + assists; fantasy points are not hockey points.
- Team L5/L10 requires that all corresponding game records are available and date/ID-distinct.
- MoneyPuck team metrics are 5v5 only; no invented goalie, lineup, odds, or betting-confidence fields.
- A partial source failure is visible in the `audit` section and should not be misrepresented as a complete slate.
- An additional independent audit checks the availability of all 5v5 event-rate columns, per-team L5/L10 game IDs, and snapshot freshness before dashboard publication.
- Because the repository is private, a public static site cannot simply fetch `data/latest.json`; the workflow creates a self-contained downloadable dashboard instead.
- These are **historical statistics**, not predicted hit probabilities or positive expected value.

## Run locally

```bash
python -m src.collect --season 2026 --output data/latest.json
python -m src.audit --input data/latest.json --report data/audit.json
python -m src.render_dashboard --input data/latest.json --output dist/Mainer_Special_Data_Observatory.html
python -m unittest discover -s tests -v
```

Python 3.11+ standard library only. Internet access is required for production collection. Source schemas may change; parsing is intentionally conservative.

## Next milestone

Independently check source totals and actual newest-game dates, then verify matchup-specific data quality before connecting this output to the tactical dashboard.
