# A coach asked for one replay. We had three denominators.

On Lotus, G2 threw 126 smokes from F7 across 121 rounds. Their defensive Operator hold rate used a third number, 104 complete full-buy inventories. A coach could read those figures on our board. Copying them by hand into a review note made it easy to mix them up.

[Open the board](https://withkeya.com/play/tactical-evidence/) and press **?**. The preview keeps the square and the question together. Press **Esc**, then **C**, and compare the result with [the Markdown we copied](evidence/coach-brief.md).

![The selected square and its replay question](evidence/coach-brief.png)

## Reproducing the gap in PyCharm

The old Evidence panel pooled position quality across all utility. We selected Evil Geniuses on Abyss and wrote two [regressions](tests/test_coverage.py). We first ran them with the Python test runner bundled with JetBrains PyCharm Community 2024.3.5 (PC-243.26053.29). Both errored because the summary returned round hits and omitted mapped and missing event totals.

One synthetic round contains two located smoke casts in the same cell and one missing origin. Counting the heatmap's round hits gives one. Counting the casts gives two, and the coverage denominator must include the third. The fix accumulates the event field from each heat tuple and the matching family's missing count, independently of round hits.

The [Python summary](engine/analysis.py) supplies a reference calculation. The [browser](web/app.js) uses event counts already in the selected shards. This adds no network request. We checked both modes on the live board.

| Same 43 eligible team rounds | Located | Missing | Coverage |
| --- | ---: | ---: | ---: |
| Smoke | 150 | 1 | 99.3% |
| All casts | 925 | 1 | 99.9% |

## An IDE inspection caught a project-boundary issue

We opened the project with PyCharm's headless inspection command. Its verbose output included unrelated libraries in the parent folder. We corrected the module's content root and checked the profile against the IDE's actual enabled inspection IDs. We removed a redundant pair of parentheses in the aggregate reader, without rebuilding the data. The next run stayed within the project. See the [sanitized tool record](evidence/pycharm.json).

To reproduce, select a Python 3.10+ interpreter and make the zstd executable available. Run the coverage class in PyCharm and then the whole tests directory. The **Verify** configuration also checks the local server and fails on a skipped compressed fixture. In **Inspect Code**, use the **Scouting** profile for this project.

## Giving Junie a testable coaching task

We checked AI access using [JetBrains Air CLI 3.2.0](.air/README.md). Its status showed an active sign-in, AI access and a stopped proxy. We used Air for the access and quota checks. We ran JetBrains Junie CLI 26.12.2 directly in a clean project copy, with the repository's [guidelines](.junie/guidelines.md) and a [task scoped to four files](.junie/coach-brief.md).

The assignment was to turn the current selection into a portable Markdown note. The note had to keep side splits meaningful when a coach changed the economy filter, work in either perspective, and survive a blocked clipboard. We also wanted a way to move between the five reports without reaching for a mouse.

Junie started with synthetic rows. An early run failed because `buildCoachBrief` did not yet exist. Its test fixture puts 11 casts into seven of 21 rounds. Only 13 complete full-buy inventories are available and five contain an Operator. Those checks make a plausible but wrong denominator visible.

Junie extended the existing profile function with an explicit economy argument. That let the note ask for full buys without changing the analyst's current filter or loading another shard. It also added shortcut handling and a guard against stale clipboard responses. The [tests](tests/test_coach_workflow.py) execute the board's own JavaScript in Node.

## Reviewing the output like an analyst

The first draft asked when a team cast from the selected square, even when the count was zero. We changed the question. On Pearl, press **2** and check C6. Sentinels have zero mapped setup hits in 227 rounds. The note now asks where they open instead and whether missing positions could obscure a use. Press **S**. Cloud9 recorded 41 hits in 124 rounds. The question shifts to the setup agent and when opponents could spot it.

We added the selected-cell preview, refined the phone controls and added two tests for the wording. Timing still requires video. Here is the question that leaves the board for Lotus.

> Does the first smoke from F7 precede a rotation, or does G2 Esports hold the site?

| Checkpoint | What actually ran |
| --- | --- |
| Before this task | PyCharm's earlier headless run passed 41 tests. A clean terminal run reproduced all 41. |
| Junie session | Junie checked 11 new cases, one existing synthetic regression and JavaScript syntax. A separate full run passed 52. |
| Reviewed release | All 54 tests passed. Desktop and 390-pixel browser checks covered each preset, self-scouting, both copy controls, keyboard copy, Evidence and Reset. |

Run `python3 check.py` with Python 3.10+, Node.js and zstd. The [session summary](evidence/junie.json) distinguishes Junie's output from the reviewed files by digest. The [browser checks](evidence/live-checks.json) record the two viewports. The earlier video shows the scouting analysis. The live board and screenshot show the new workflow.

Codex assisted with the analysis engine, test review, final changes, verification and packaging. Qwen reviewed an English copy excerpt. The browser builds the note deterministically from the selected statistics. It sends no prompt to a model.
