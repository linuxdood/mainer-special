# MAINER SPECIAL — Project State and Operating Contract

**Last governance review:** 2026-11-16 (America/Toronto)  
**Repository:** `linuxdood/mainer-special` (private)  
**Development branch:** `audit/sites-consolidation-v2`  
**PR:** [#1](https://github.com/linuxdood/mainer-special/pull/1) — draft / unmerged at review  
**Last validated application baseline (not a permanent HEAD pointer):** `1b66d3e1ced528d04220cc7f44c5f77199aa6c02` (v2.5)  
**Baseline CI:** [PR Offline Regression #43789603522](https://github.com/linuxdood/mainer-special/actions/runs/43789603522) — success for the baseline commit  
**Published-site URL:** https://mainer-special.linuxdood.chatgpt.site/ (private)

## Current state: keep evidence categories separate

| State | What we know | Evidence level |
| --- | --- | --- |
| GitHub development | Branch PR #1 pointed to v2.5 baseline commit at governance review | Directly verified through GitHub connector on 2026-11-16 |
| Automated regression | Baseline commit's PR regression completed successfully | Directly verified through GitHub Actions |
| User-approved UI | v2.4 roster/lineup layout, coaching commentary, team profile, player research and tactical pressure were explicitly approved | User review in project conversations |
| Sites v2.5 preview | User has reported v2.5 was built/tested in Sites | User-reported; separate Sites inspection not available from GitHub |
| Sites v2.5 publication | User reports v2.5 was published November 15, 2026 | **User-reported, NOT independently verified in this session** |
| Live Sites release SHA | Not independently observed via Sites version history | **Unverified — do not infer from PR or HTML artifact** |
| Daily GitHub collection | `.github/workflows/daily-data.yml` schedules 13:00 UTC (08:00 EST, 09:00 EDT), and also supports manual runs | Schedule configured; today's scheduled execution not verified |
| Daily Sites refresh | Not confirmed configured or active | **Not implemented/verified** |

A reported publication is important project context, but **does not authorize claiming the remote deployment has been inspected**. Never automatically downgrade to a previously discussed v2.4 state. The last reviewed baseline is **v2.5**, subject to checking newer changes.

## Non-negotiable startup reconciliation (every new chat and before edits)

1. **Fetch live GitHub state**: PR #1 (state, draft, base, head SHA), development branch and relevant files. Do not treat this document's baseline SHA as current HEAD.
2. **Read this file, `docs/PROTECTED_FEATURES.md`, and `docs/RELEASE_HISTORY.md`** before planning modifications.
3. **Match an exact commit to CI** (successful run ID, status, artifact). Success on an older commit does not validate a newer one.
4. **Check Sites separately** using actual Sites editor/version history where accessible. If inaccessible, report the last user confirmation and its verification status clearly.
5. **Reconcile differences** between GitHub branch, tests, preview and live publication. If inconsistent, pause publishing/destructive edits and report discrepancy.
6. **Inspect changed components and test contracts**; preserve approved layout and behavior, not only section headings.
7. **Run regression before recommending a Sites preview**. Use actual source SHA + exact workflow run/artifact; never guess a release number.
8. **No merges, published-site changes, schedules, connector permissions or destructive actions without user approval**.

## Protected design and integrity

See [docs/PROTECTED_FEATURES.md](docs/PROTECTED_FEATURES.md). The protected set includes Matchup Interpretation and sourced coaching intelligence; Recent Tactical Pressure; Team Profile; compact matchup tiles and L5/L10 form; Daily Shortlist; player opportunity cards and cross-market; centered expandable Lineups with PP1/PP2/PK1/PK2 and observation/projection labels; historical prospective audits; traceable sources and conservative missing-data handling.

No unsupported coach/system assertions, bookmaker value/odds, lineups, starting goalies, PP/PK deployment, probabilities or returns may be invented. All-situations and 5v5 statistics must remain clearly distinguished.

## Next authorized objective

**Governance hardening only (2026-11-16):** Add authoritative state, protected-feature and release-history docs; add automated contract checks; correct stale PR metadata. Do not change the dashboard display or the live Sites deployment as part of governance.

**Proposed next product objective, NOT yet authorized for deployment:** Verify today's daily collector and design a separately validated, fail-closed daily Sites data refresh. Determine whether Sites scheduled tasks can access GitHub artifact/data unattended; do not promise automatic publishing without an end-to-end test.

## Release protocol

Maintain [docs/RELEASE_HISTORY.md](docs/RELEASE_HISTORY.md) with evidence and dates. Software releases, daily data snapshots, Sites preview creation and Sites live publishing are four distinct actions. Each deployment entry needs an observed Sites version, live URL, source SHA, deployment time, verification method, approver, and rollback reference. **Unknown fields stay unknown**, never guessed.

When updating this contract, make the smallest possible change on the development PR. Never reset or replace the published site to “catch up” with this document.
