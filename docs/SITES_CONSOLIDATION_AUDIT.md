# MAINER SPECIAL — Sites consolidation audit

Audit date: 2026-11-15
Source of truth: `linuxdood/mainer-special` at `c873902c0a28cb1b2a2dfe93cc6932ba8afa433d`.
Hosted reference: user-supplied full-page screenshot of `https://mainer-special.linuxdood.chatgpt.site/`; live hosted source was not available for direct inspection (private access).
**This is a visual/source audit, not a deployed-code diff.**

## Conclusion

The current GitHub matchup renderer (`src/render_matchups.py`) implements later features omitted from the published v1.6-style page. The hosted screenshot instead displays an older 5v5 tactical research dashboard with a separate Historical Validation panel. Therefore restoring the latest repo-generated dashboard wholesale would also lose valuable hosted features. Consolidation is required.

## Required preservation (hosted dashboard)

1. **Recent Tactical Pressure · Rolling Team Results** — retain L5/L10 controls, the game-based pressure metrics, visibility of coverage gaps and evidence notes.
2. **Team Profile · Contextual Matchup Lens** — retain side-by-side comparison with common-scale metric bars, team identity, metric definitions and evidence.
3. **Matchup Interpretation · Evidence-Based, Not a Bet** — retain prose explaining matchup direction and uncertainties. Restore *sourced coaching/system context* (forecheck, neutral-zone structure, defensive coverage, transition and special teams) only when verified; otherwise mark unavailable. Distinguish documented coaching strategy from data-derived interpretations.

## Preserve from current GitHub renderer

- Game tiles show **L5** result strips via `formstrip(...,5)`.
- Selected matchup expands to **L10** strips via `formstrip(...)`.
- Player evidence icon legend with `title` help and keyboard focus.
- Compact player cards; L10 and L5 hits; all-situations TOI; separately verified 5v5/5v4 PP TOI; momentum.
- Slate-wide Daily Research Shortlist (max eight, with per-game/market/player constraints) and drill-down.
- Descriptive overall 5v5 matchup assessment and pressure signals.
- Prospective screening audit with frozen pregame records and only verified retrospective outcomes.
- Explicit uncertainty: no unverified lineups, coaches, odds, goalies, probabilities, or profitability claims.

## Observed gaps and disposition

| Feature | Hosted screenshot | GitHub current renderer | Consolidation requirement |
|---|---|---|---|
| Recent Tactical Pressure | Present | Not as dedicated named section | **KEEP** hosted component |
| Contextual Matchup Lens | Present | 5v5 L5/L10 team table, different layout | **KEEP** hosted visual lens |
| Matchup Interpretation | Present, statistical narrative | descriptive assessment and signals | **MERGE**, restore sourced coaching/system commentary |
| Slate game tiles L5 | screenshot shows L10 strips | explicitly L5 | **RESTORE** GitHub behavior |
| Expanded matchup L10 | present on hosted in some player history, but team form lacks desired expanded L10 | explicitly L10 | **RESTORE** |
| Player legend, TOI, momentum | not visible | implemented | **RESTORE** |
| Slate shortlist | not visible | implemented | **RESTORE** |
| Historical validation | present, no records in screenshot | immutable pregame archive and outcomes | **CONNECT** without overwriting historical records |

## Existing automated coverage

`scripts/smoke_matchups.cjs` already asserts L5 tiles, L10 expanded form, player legend, accessible hover descriptions, compact cards, TOI/situation splits, momentum, shortlist counts and frozen audit reporting. The GitHub Actions workflow `.github/workflows/daily-data.yml` runs unit tests, live collection, audit, backtest, renderer, and this smoke test; then uploads an artifact and commits validated JSON. This does **not** publish changes automatically to ChatGPT Sites.

## Implementation order / acceptance gates

1. Recover or export actual Sites source before replacing any hosted component.
2. Build a **single consolidated interface** drawing from both the hosted components and repo render logic. Keep the above three protected sections unchanged in purpose and quality.
3. Add sourced coaching/system context with explicit provenance, date and unavailable state. No invented coach styles.
4. Extend tests to assert the three protected sections, coach-system provenance gating, L5 tile/L10 detail, player analytics, shortlist, and backtest history.
5. Test with a known frozen snapshot, review screenshots of all expanded states, and ensure the existing published site remains available.
6. Deploy to existing private Site only after review; verify the generated artifact commit/hash and Sites release correspond.
7. Preserve source version/release manifest; keep repo `main` authoritative.

## Known limitations

- The published Site was assessed from a user screenshot, not live source. Visibility does not prove underlying functionality.
- The latest GitHub renderer does not by itself implement the three hosted named sections or dedicated verified coach system analysis.
- The repo GitHub Action uploads an offline artifact and commits data; no verified Sites deployment integration exists.
- Historical hit rate is not a calibrated probability; ROI is not possible without captured odds.
