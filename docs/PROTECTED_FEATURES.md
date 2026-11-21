# MAINER SPECIAL — Protected Features Register

**Owner approval:** Existing user-approved v2.4–v2.6 design, including independently collapsible major sections reviewed on November 16; changes to protected behavior or layout require explicit authorization.  
**Source of current implementation:** `src/render_matchups.py` on the development branch.  
**Protection applies to behavior, visual hierarchy, supporting data and provenance — not headings alone.**

| ID | Feature | Preservation / regression contract |
| --- | --- | --- |
| PF-01 | Slate Overview and selected matchup | Dense two-team matchup tiles, team identity, game time, observed L5 result chips on tiles, selected-game L10 team form, expandable deeper supporting stats |
| PF-02 | Daily Research Shortlist | Compact list (not large repeated cards), event buttons, adjustable L10 threshold, per-player/per-market variety, direct matchup drilldown, evidence labels and historical scope |
| PF-03 | Team Profile · Contextual Matchup Lens | High-priority placement, side-by-side same-scale 5v5 rates, clear offensive vs conceded meaning, readable chart and source integrity |
| PF-04 | Matchup Interpretation · Evidence-Based, Not a Bet | **Approved coaching commentary must not be removed, flattened into generic caveats, or replaced without permission**; source-linked coaches, tactical priorities and system-vs-system narrative, Corsi/Fenwick/xG/high-danger evidence, clear separation of observed results from coaching objectives |
| PF-05 | Player Opportunity Intelligence | Historical candidate evidence icons with hover help, L5/L10 hit records, observed all-situations and PP/5v5 TOI, momentum, readable compact cards, event/team/threshold/search/sort controls |
| PF-06 | Cross-Market Opportunities | Expandable cross-event history for the same player; do not imply same-game correlation, joint probability or betting value |
| PF-07 | Recent Tactical Pressure · Rolling Team Results | Complete L5 and L10 all-situations pressure when official source reconciliation succeeds; separately labelled 5v5 context; retain expandable details, metric units, source limits and lower-priority section placement |
| PF-08 | Lineups | Expandable within selected matchup; side-by-side centered **each team within its half**; four forward lines, three defensive pairs, listed goaltenders; without forced photos/flags |
| PF-09 | Special Teams | Visible **PP1, PP2, PK1, PK2** for each team in Lineups, dated source links, observed-versus-projected distinction. Never fill missing units with guessed names or silently reuse old lineups |
| PF-10 | Historical Validation | Preserve prospective pregame candidate freeze, separate retrospective actual outcomes and honest sample coverage. No hindsight leakage or unverified hit-rate/profitability claims |
| PF-11 | Provenance and safety | Source links, timestamps, revision metadata, clear stale/unavailable states; separate all-situations from 5v5; never fabricate odds, confirmed rosters, injuries, probabilities, goalie starts or coach-specific tactical schemes |
| PF-12 | Approved aesthetics / UX | Muted light-slate page canvas, legible contrast, dark analytical panels, compact text hierarchy; no unsolicited broad redesign |

## Approved v2.6 UX — implemented and visually reviewed in an unpublished Sites preview (2026-11-16)

**Expand-by-default, independently collapsible major sections.** Reuse the existing Lineups `details/summary` interaction pattern throughout the dashboard, rather than creating an unrelated control style.

Acceptance criteria:
- All **major sections are expanded on initial load**, then the reader may collapse or reopen each independently to track progress.
- Provide consistent, clearly visible headings and disclosure indicators. Collapse the *section content*, not its identifying title.
- Apply to Slate Overview, Daily Research Shortlist, selected matchup overview/form, Team Profile, Matchup Interpretation, Player Opportunity Intelligence, Recent Tactical Pressure, and Historical Validation. Leave informational site header visible.
- Preserve existing nested disclosures, including **Lineups** (now initially expanded, matching other major sections), Cross-Market, L5/L10 tactical details, and player evidence expansion. Do not inadvertently auto-open/collapse these nested controls or lose filter selections.
- No data refresh, unexpected scroll jumps, changed selected matchup, lost search/filter values, source-link removal or lost data on collapse.
- Maintain keyboard accessibility, native disclosure semantics and mobile readability.
- Add regression assertions and review an **unpublished** Sites preview before publishing. Protected PF-01–PF-12 features must still pass.

**Status:** Implemented in `src/render_matchups.py` on the development branch, regression-tested and user-reported visually approved in Sites v2.6 preview. The feature is **not independently confirmed published live**. Successful PR regression #43927668673 tested `1ee5c634ddad89976bfc14d4a6487879d785ee60`; the latest dev hardening regression #43944933400 also passed. Preserve the approved behavior during branch consolidation.

## November 19 production refinements

Preserve the approved v2.6 disclosure behavior, centered lineup columns, stronger contrast on lineup headings and PP/PK unit badges, and the plain-language interpretation of verified L10 5-on-5 matchup rates. Sites v9 publication and the distinct upstream renderer checks are recorded in [release history](RELEASE_HISTORY.md).

## Change-control procedure

1. Before changing a protected area, identify the affected PF IDs and ask for permission if the proposed change would modify an approved feature or layout.
2. Record precisely what may change and what must remain unchanged.
3. Extend automated tests for any new condition. Test real generated DOM/HTML where possible; a string being present is not proof its interaction works.
4. Confirm the **exact tested SHA** and visibly review an unpublished Sites preview.
5. Promote to live only on explicit approval; record release evidence in `docs/RELEASE_HISTORY.md`.
6. If tests pass but the live Sites interface diverges, treat as a release blocker, not grounds for overwriting the site.

## Explicitly nonprotected / open research

- Automation mechanism for daily data updates is not approved or proven.
- The production hobby path on `main` collects previous-game lineup and PP/PK observations, cross-checks rosters and attaches dated reviewed coaching where available. These are not verified future-game lineups, guaranteed units, or automatic ongoing coach research. Fixed historical reference-slate records are **not** a live data feed.
- Site deployment mechanism and automatic preview/publishing are not proven by GitHub CI.

## Minimum required code signals (not a complete browser QA)

`scripts/smoke_matchups.cjs` and `tests/test_project_governance.py` check key headings/data-contract anchors. These are safety nets, **not** replacements for source or visual review.
