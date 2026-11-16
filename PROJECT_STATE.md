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

## Daily briefing repair milestone — 2026-11-16

- **Verified dev-only build:** exact commit `099fbed183dc283898f5738f452bba79cb30c22c`, successful [PR Offline Regression #43924377826](https://github.com/linuxdood/mainer-special/actions/runs/43924377826), **80 Python tests**, JavaScript smoke for both standard and complete daily previews.
- **Review artifact:** `mainer-pr-daily-official-preview` (artifact ID `14254993003`) with `Mainer_Special_Daily_Official_Preview.html`; **unpublished**. Complete Nov 16 readiness audit: `ready_for_auto_publish=True`, `issues=[]`, four roster-verified clubs and both games' **observed previous-game** lines and PP1/PP2/PK1/PK2.
- **Official-history screening:** MTL nine player-market records (was zero in uploaded Nov 16 preview), NYR seventeen, VAN eight, UTA twelve. Names resolved by official NHL player IDs against current rosters; records with missing identity are suppressed rather than guessed. Note: market records are not unique people.
- **Coaching:** four source-reviewed profiles dated 2026-11-16; reuse automatically expires after seven days without a new review. The dated commentary is evidence of published coaching priorities, not today's independently reconfirmed tactics or confirmed game-day lines.
- **Lineups:** prior-game on-ice groupings from dated daily.hockey page, cross-checked against NHL previous-game official boxscores by jersey/role; goalie list is **current roster**, not predicted starters. None is represented as tonight's confirmed lineup.
- **Source check:** one early NYR boxscore (2026020010) was excluded because of reconciliation; its most recent ten games are separately verified. Last-ten audit passed.
- **Important:** these changes are on the draft development branch only. No GitHub `main` merge, no automatic daily data deployment, no Sites preview load or publication has occurred in this session. Never call it live. The production `main` collection workflow and Sites publication remain separate and require an explicitly approved rollout.
- **Next gate:** user visually reviews `mainer-pr-daily-official-preview` in existing Sites project; check all protected sections/links and data. Then separately authorize deployment to production and evaluate unattended Sites refresh access before setting any schedule. The requested expandable-by-default major sections remain a protected upcoming backlog feature, not included in this repair.

## Next authorized objective

**Governance safeguards completed (2026-11-16):** Authoritative state, protected-feature and release-history docs, automated contract checks, and corrected PR metadata are in the development branch. The live site was not modified by governance work.

**Next workstream A — daily data availability:** Verify the scheduled collector and its latest completed run, reconcile actual Sites v2.5 publication separately, and design a validated daily Sites data refresh. Test unattended GitHub/Sites permissions and avoid promising auto-publishing before verified. Do not activate recurring publishing without explicit approval.

**Next workstream B — approved UX request (2026-11-16; pending implementation):** Make **every major dashboard section independently collapsible**, using the same native expandable pattern as the existing Lineups panel. **All major sections must initially render expanded** each time the page loads; a user can collapse sections individually as they progress through their review. Collapsing must hide only that section's body, not discard filtered player state, change selected matchup, alter data collection, or remove content. Preserve all existing layouts, interactions, source/provenance notes, and nested expanders (including Lineups, Cross-Market, tactical L5/L10 and candidate explanations). A collapse/expand action must not force expensive re-rendering or unexpected auto-scroll. Verify responsive desktop/mobile behavior, keyboard navigation and screen-reader semantics. **Add this via a new unpublished Sites preview and regression tests; do not deploy until user approves.** The user explicitly requested this UX in this conversation; priority order against automation can be decided when implementation begins.

## Release protocol

Maintain [docs/RELEASE_HISTORY.md](docs/RELEASE_HISTORY.md) with evidence and dates. Software releases, daily data snapshots, Sites preview creation and Sites live publishing are four distinct actions. Each deployment entry needs an observed Sites version, live URL, source SHA, deployment time, verification method, approver, and rollback reference. **Unknown fields stay unknown**, never guessed.

When updating this contract, make the smallest possible change on the development PR. Never reset or replace the published site to “catch up” with this document.
