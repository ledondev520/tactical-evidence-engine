# Verification notes

The [aggregate receipt](cloud_857_receipt.json) anchors the 12,088,760-byte JSON report at SHA-256 `2d2b89275bf8e5e20d371e2bb73422fd0674e8592428fa3bfad91b0e6378ca2a`. It covers 857 indexed series, including 40 without eligible games. The remaining 817 supplied 1,983 games.

## Development checks

The original cloud ingestion had 28 tests. Sharding brought the suite to 38. The previous 41 include two checks of utility-family coverage and a loopback HTTP smoke test. Use `python3 check.py` and open [the PyCharm record](pycharm.json) for the source hashes. The inspection profile raised one weak naming warning on the required unittest hook `BundleTests.setUpClass`. We retained the hook. The tests passed with no skips.

## Reviewed release

Junie added 11 Node-backed cases. Two more exercise the reviewed replay questions. Run `python3 check.py` for 54 cases. See the [run summary](junie.json), [Air status](../.air/status.json), [live browser checks](live-checks.json) and [copied Markdown](coach-brief.md). The static export omits the duplicate single report. Its 1,094 shards are byte-identical to the source. Decimal notation accounts for two additional manifest bytes on the public site.

## Browser checks on the earlier build

- In Ego Chromium, we disabled the HTTP cache and measured from navigation to two animation frames after the initial readout showed F7 with 121 of 265 rounds. The medians over five runs were 97.0 ms at 1920 × 1080 and 97.3 ms at 390 × 844. [Samples](release_load.json) include the viewport, encoded response-body sizes and horizontal overflow. Results are local measurements.
- Every navigation requested the manifest (20,563 bytes), G2 Lotus (20,545) and Cloud9 Lotus (23,591). JSON totaled 64,699 bytes. The complete initial load used 106,518 body bytes. The earlier [sharding benchmark](browser_857.json) predates the coverage panel and used a different desktop size.
- We checked all five briefs, E9 to F7 selection, side changes, setup, recon, smoke, full buys, Operator, the Cloud9 perspective, Evidence and reset. At phone width, tapping the summary moved to the coaching card. No horizontal overflow was measured.
- On Evil Geniuses / Abyss, the selected-family message showed 150 of 151 smoke origins mapped and 925 of 926 across all families. Both views had 43 team rounds.

The report has no match IDs or replay timestamps. It can prioritize a manual review. It cannot automatically seek to a clip or infer an effect's landing location.
