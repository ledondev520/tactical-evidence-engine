# Tactical Evidence Engine

**What should Cloud9 look for before playing G2 on Lotus?** In 146 defensive rounds G2 cast smoke from F7 in 121. Cloud9 did so in one of 134. Open the board on this square, check the uncertainty, and decide what to verify in replay.

![Lotus scouting board with F7 selected](evidence/lotus.png)

[Open the live demo](https://withkeya.com/play/tactical-evidence/) · [2m 40s walkthrough](evidence/demo.md) · [Verification](evidence/verification.md) · [Cloud receipt](evidence/cloud_857_receipt.json) · [PyCharm, Junie and Air workflow](AI_SHOWCASE.md)

## Open the board

Run this command from the project folder with Python 3.10 or later. The bundled report works without a build, package installation or external service.

```sh
python3 check.py serve
```

Open [the local scouting board](http://127.0.0.1:8080/). Stop it with Ctrl+C.

1. Select a **Featured Matchup Brief**. It restores the opponent, map, utility family, both sides, all buys and the exact square. On a phone, tap the Anti-Strat strip above the grid to reach the full card.
2. Read F7 on Lotus. G2 made 126 smoke casts there in 121 distinct rounds. Toggle Defense to see the split. Click a square or use arrow keys and Enter. The colored background is smoothed, while the numbers are exact.
3. Choose **Self-scouting** to put Cloud9 first. The active card reverses the comparison. The five preset labels always show the opponent minus Cloud9 in percentage points (pp).
4. Switch to **Operator** for freeze-end starting cells and the economy breakdown. **Evidence** explains the denominators and source quality. Reset returns to G2 on Lotus.

## Take one question into film review

Press **?** for a live preview of the selected cell. Choose **Copy Coach Brief** or press **C** on the board. Paste the [resulting Markdown](evidence/coach-brief.md) into a review note. If copying is blocked, the board selects the text for manual copying.

| Keys | Action |
| --- | --- |
| 1–5 | Open Lotus, Pearl, Haven, Corrode or Icebox |
| S | Switch between opponent scouting and Cloud9 self-scouting |
| R | Restore the first report |
| Arrow keys, Enter | Move between grid cells and select one |
| ? and Esc | Open keyboard help and dismiss it |
| C | Copy a brief for the selected cell |

The side breakdown keeps the selected economy. The full-buy hold line keeps the selected side and always uses complete full-buy inventories. Try Defense and Eco on Lotus. The smoke sample changes while the full-buy reference stays at 31/104. Switch to Operator for freeze-end starts. Shortcuts yield to form fields and open dialogs.

![Coach brief preview and keyboard controls](evidence/coach-brief.png)

## Run in PyCharm

Open the repository root and select a Python 3.10+ interpreter once. No pip packages are required. **Board** launches the loopback server. **Verify** runs the tests. **Verify and open server** runs both in sequence. Click the printed URL. Use `python3 check.py serve --port 8081` if 8080 is occupied.

For full verification, install the `zstd` executable on PATH for the compressed fixture. Node.js runs the workflow regressions and JavaScript syntax check. On macOS with Homebrew, run `brew install zstd node`. On Ubuntu, use `sudo apt install zstd nodejs`. A missing zstd fixture fails verification. Board remains available with Python alone.

```sh
python3 check.py        # Run all 54 tests
python3 check.py demo   # Verify, then serve only web/ on loopback
```

The [Scouting inspection profile](.idea/inspectionProfiles/Scouting.xml) and [Junie guidelines](.junie/guidelines.md) cover the same review path. Select Evil Geniuses, Abyss, Smoke, both sides and all buys. Open Evidence to see **150 of 151 mapped**. Switch to All casts for **925 of 926**. There are 43 team rounds in both cases.

## Coverage

The GCP run read all **857 indexed GRID series**. Of those, 817 had eligible games and 40 had none. All **1,983** eligible games were processed across 13 maps and 160 teams. The report covers 40,623 rounds, 81,246 team rounds and **1,340,351 ability casts**. Of these, 1,340,086 were located (99.98%) and 265 had no position. One ambiguous round was excluded. The cloud receipt includes rollback counts and the source revision.

Cloud9 is team ID `79` with 962 team rounds and 16,489 casts. Each comparison uses all available games for each team under identical filters. The aggregate does not retain meeting IDs or round sequences. A pair of team names therefore describes a scouting comparison across schedules.

## Five replay priorities

Each rate counts rounds with at least one matching cast origin. Brackets give pointwise Wilson 95% intervals. The gap and corrected test use both sides pooled. The side splits in the last column help a coach choose footage.

| Opponent and cell | Opponent | Cloud9 | Gap | Adjusted p | First replay check |
| --- | --- | --- | ---: | ---: | --- |
| G2 Esports · Lotus · smoke F7 | 121/265 [39.8–51.7%] | 2/289 [0.2–2.5%] | +45.0 pp | 6.62e-40 | Defense accounts for all 121 G2 hits. Compare 121/146 with C9's 1/134 and check timing before calling a rotation. |
| Sentinels · Pearl · setup C6 | 0/227 [0.0–1.7%] | 41/124 [25.4–41.7%] | −33.1 pp | 2.78e-17 | On attack C9 used C6 in 41/52 rounds against SEN's 0/115 across their games. Test a second origin to avoid a repeat tell. |
| 100 Thieves · Haven · smoke G3 | 15/165 [5.6–14.5%] | 73/173 [35.1–49.6%] | −33.1 pp | 1.73e-8 | Attack accounts for 14/70 for 100T and 73/92 for C9. Compare the first smoke timings before changing tempo. |
| NRG · Corrode · smoke G4 | 3/81 [1.3–10.3%] | 30/61 [37.1–61.4%] | −45.5 pp | 1.40e-6 | Attack produced 3/38 for NRG and 30/35 for C9. Rehearse delaying the C9 cue. |
| Evil Geniuses · Icebox · setup C8 | 20/52 [26.5–52.0%] | 1/94 [0.2–5.8%] | +37.4 pp | 1.44e-5 | EG used C8 on 20/26 attacks versus C9's 1/43. Check the agent mix before planning a response. |

The offline screen covers these five opponents on shared maps. It includes all casts, smoke, setup and recon across all buys plus full-buy Operator starts with complete inventory. Both teams need at least 50 rounds in each comparison. Every eligible layer contributes 100 squares to the correction, including empty squares. A display candidate needs 20 or more hits for at least one team. We use a two-sided Fisher exact test with probability ties, multiply by 14,600 and require adjusted p below .05. In ascending p order we take one result per opponent and map, skipping repeats. All five selected results concern utility.

The screen assumes independent rounds. Games share conditions, teams can meet, and lineup mix varies. The aggregate cannot support match-cluster adjustments. These are exploratory differences under the round model. Intervals are pointwise, and the highlighted side is the larger absolute side gap for review only. The data establish neither timing nor a causal effect on winning.

## First-load cost

The hosted demo reads a 20,565-byte manifest and two team/map slices (20,545 and 23,591 bytes). This is **64,701 bytes** of JSON, 99.46% less than the 12,088,760-byte single report. The seven unique files for the initial view total 117,198 uncompressed bytes. Copying a note requires no further request. The board caches slices by team and map and ignores late responses after a selection changes.

The local source uses a 20,563-byte manifest and includes the original aggregate for offline checks. The web export omits that duplicate aggregate and uses scientific notation for long decimal endpoints. Parsed values match exactly. The [earlier loopback benchmark](evidence/release_load.json) describes the build before Coach Brief. [Live checks](evidence/live-checks.json) cover the current desktop and phone layouts.

## Design

![Architecture of the evidence pipeline](architecture.svg)

- The worker reads the series index, selects finished games in valid sessions, decodes JSON Lines sequentially and builds a per-series supplement lookup. It keeps the projected state and reversible round observations for one series at a time. It never materializes the decompressed corpus.
- The output groups observations by stable team ID, map, live round side and economy band. The display uses the last observed team name. Cloud9 uses team ID `79`. Game Changers teams retain their own IDs.
- Each heat tuple holds `[cell, distinctRoundHits, eventCount, zBandCounts]`. The all-casts layer deduplicates across families. Z counts use mapped events. The report includes counts of missing observations, source quality, inventory coverage, starting cells and agents. Raw positions, event IDs, timestamps and individual player records stay out of the artifact.
- The static client merges matching rows, computes Wilson intervals from counts and renders a canvas with a keyboard-accessible button grid. No runtime model, telemetry, data service, framework or build step is required.

## Verified data contract

Sources include the [official guide](https://github.com/cloud9esports/stl-hackathon-2026-grid-starter/blob/main/AGENTS.md), [event specification](https://github.com/cloud9esports/stl-hackathon-2026-grid-starter#the-grid-event-format) and [ability supplement](https://github.com/cloud9esports/stl-hackathon-2026-grid-starter/blob/main/val-ability-supplements/README.md). The GCP run was pinned to revision `af2355877299e99b27e247951415e6fb5a40fc82`.

| Input | Observed fields and handling |
| --- | --- |
| Index | `val/series.csv` provides `series_id`, `file` and `ability_supplement`. The index lists 857 VAL series and 856 supplement paths. A blank path allows feed-only positions. |
| Eligibility | `meta/games.csv` provides `title`, `series_id`, `game_id`, `session`, `session_valid`, `finished`. Only completed VAL games in valid sessions qualify. |
| Envelope | `seriesId`, `sequenceNumber`, `occurredAt`, `events[]`. A new `grid-started-feed` begins a fresh session. A non-increasing sequence inside one session fails the run. |
| Event | `id`, `type`, `actor`, `target`, `includesFullState`. Some events omit `seriesState`. The engine merges fields from partial `seriesState.games[]` by ID. It uses absolute snapshots and ignores additive `seriesStateDelta` to avoid double counting. |
| Round | `game-started-round` and `game-ended-round` identify the game via `actor.id` and round via `target.id`. Reversed starts clear the corresponding records. Ambiguous cast reversals during an active round exclude that round. |
| Freeze-end | `round-ended-freezetime` carries the round in `actor.id`. Use a full game state with `teams[].side`, `loadoutValue`, `players[].character.name`, `inventory.items[].id`, `quantity` and `position`. A missing full freeze snapshot excludes the round. Incomplete inventories do not enter the hold denominator. |
| Cast | `player-used-ability` exposes `target.id` for the ability and `actor.state.teamId`. Join `events[].id` to `grid_event_id` with matching series, game and player IDs. Ignore unattached supplement rows where `in_grid` is false. |
| Spatial supplement | `quality`, `interpolated.position.{x,y,z}`, `view`, `velocity`, `frame_before`, `frame_after`, `offset_ms`. Only quality `ok` uses interpolation. Otherwise prefer a valid frame within 500 ms, then `actor.state.game.position` in 2D. Missing coordinates remain unmapped. |

The coordinate grid divides `map.bounds.min/max` into ten equal bins on each axis. Column A starts at minimum X, row 1 at maximum Y. Z is measured in 200 cm bands, with negative values floored. A missing Z contributes only to XY counts. The panel stretches normalized coordinates to fit. It has no map artwork, wall geometry or inferred landing points. Color smoothing affects the background only. The legend scales to each view's peak.

The setup, smoke and recon groups are explicit ID lists in `engine/grid.py`. Other catches remaining IDs. Economy is a declared heuristic for total team loadout value at freeze-end. Eco is below 10,000 credits, light is 10,000–19,999, full is at least 20,000, and absent values remain unknown. Ownership and starting cells do not establish a purchase, transfer history or subsequent movement.

The denominator for a cast cell is all eligible team rounds in the selected slice. A hold uses only complete inventories. Comparisons use each team's available games under the same filters. Outside a preset, the most frequent cell breaks ties by ascending cell ID. Wilson intervals describe pointwise uncertainty. Shared matches, searching across many cells, low-rate sampling and missing positions limit interpretation. Treat any peak as a replay hypothesis. The small-sample threshold of 30 is a UI warning.

## Rebuild from the aggregate and test

The splitter reads only the v1 JSON and checks its digest against the local cloud receipt for this release. It writes 1,094 team/map files and then publishes the manifest. Keep the supplied full aggregate in place. Rebuild the shards after replacing a report in a separate working copy.

```sh
python3 scripts/shard_scouting_data.py
python3 -m unittest discover -s tests -v
node --check web/app.js
```

The test suite uses synthetic compressed input and the bundled statistics. Install the `zstd` command for the compressed fixture. The offline splitter uses the Python standard library. Never run the sample ingestion command in this release directory, since it replaces the aggregate.

## Full ingestion on a private GCP worker

The recorded cloud run took 2,678 seconds for aggregation. Only repeat ingestion within approved data access and compute limits. Use an isolated GCP worker and a standalone project copy. The following commands are for that worker only.

```sh
export STL_DATA_DIR="../stl-hackathon-2026-grid-starter"
git clone --filter=blob:none --no-checkout https://github.com/cloud9esports/stl-hackathon-2026-grid-starter.git "$STL_DATA_DIR"
git -C "$STL_DATA_DIR" sparse-checkout set --no-cone '/val/*' '/val-ability-supplements/*' '/meta/games.csv' '/AGENTS.md' '/LICENSE.md'
git -C "$STL_DATA_DIR" checkout --detach af2355877299e99b27e247951415e6fb5a40fc82
python3 scripts/aggregate_grid_cloud.py --cloud --expect-series 857
python3 scripts/shard_scouting_data.py
python3 -m unittest discover -s tests -v
```

The cloud flag checks for a Compute Engine guest or Cloud Run Job. Inspect the printed counts for indexed series, invalid sessions, skipped rounds, games without usable evidence and positional coverage. Reconcile `eligible_games_unseen` before relying on a full report. Validate the output size and review the aggregate for release suitability. Return only reviewed statistics and QA receipts. The indexed series count is independent of the number of usable results.

## Tooling and rights

PyCharm's [test runner and Scouting inspection](evidence/pycharm.json) helped separate cast counts from rounds. [Junie](.junie/coach-brief.md) implemented the Markdown export and keyboard controls. [Air CLI](.air/README.md) checked access and quota. Read [the workflow story](AI_SHOWCASE.md) for the failing case, review changes and reproduction steps. No account or AI service is needed to use the board.

The [MIT license](LICENSE) applies to original software. [Cloud9's GRID data terms](https://github.com/cloud9esports/stl-hackathon-2026-grid-starter/blob/main/LICENSE.md) govern the underlying data and relevant derived material. Keep the outputs for permitted hackathon use. Do not redistribute raw files, extracts, reversible caches or databases. Stop using the data when the permitted period ends. Before sharing a submission, check rights for the specific artifacts and inspect `git diff --cached --name-only`. No team affiliation or endorsement is implied.
