# Nanjing older-adult heat-adaptation priority transitions — partial replication v1.0.0

Partial replication materials for *Mapping Heat-Adaptation Priority Transitions for Older Adults in Central Nanjing: The Role of Candidate-Resource Proximity* (Yao Fang, Xiaokui Wang and Yao Xiao). This archive contains selected analytical code, specifications and aggregate outputs, rather than the full historical input dataset.

## Run
Use Python 3.13.5 and `python -m pip install -r requirements.txt`. The exact core pins are retained from the v2 clean macOS test. The v2.1 code was subsequently independently tested in a clean macOS arm64 Python 3.13.5 environment on 30 November 2026. See documentation/INDEPENDENT_REPLAY_SUMMARY.md.

`python examples/run_demo.py --output demo_run`

The example is synthetic only. With lawfully acquired, version-matched prepared inputs:

`python code/run_core.py --grid grid.gpkg --points points.gpkg --output new_results`

`python code/classify.py --components components.csv --output classifications.csv`

See documentation/INPUT_SCHEMA.csv. Use explicitly named ndvi_2025 and ndbi_2025; do not automatically rename unknown legacy fields. District label is optional. Missing temperatures remain missing. Output scores and flags from real private inputs are private unless separately cleared. The reference uses 15,101 cells and the ensemble 15,094; S04 is the category-level bounded union. Scenario summary comparisons use S00 on common support and the scenario-specific top-set share. Classifier uses full manuscript labels, rejecting non-finite inputs.

## Content and scope
Mathematical grid specification and counts, 12 Landsat product IDs, reconstructed 2025 GEE code (not recovered historic export), core model, historical rule extracts and grid/thermal aggregation excerpts, deterministic medoid/park helpers, classifier, scenario definitions, normalisation bounds and aggregate summaries are included. The GEE export switch remains off. Upstream excerpts and optional scripts are not a complete workflow; some historical input data and task history remain missing. Local Moran optional excerpt requires a separate compatible environment. Both the 23 October 2026 replay and the 30 November 2026 independent replay reproduced all 30,190 archived B and corrected R pseudo-p values exactly. The original corrected-run script and runtime log remain unavailable.

Two real-data tables (demand-side and component classifier) were constructed and verified privately, but are **not included** here pending permissions. All original POI, exact cell IDs/outputs, C/R/distances and ledgers remain private. Extended MAUP, point/polygon, governance, park extraction and QA scripts are staged in the private review package, not fully replayed or cleared.

## Release
This is the first public release. Cite the versioned repository using `CITATION.cff`.

See LICENSE_CODE.txt and documentation/LICENSE_AND_ATTRIBUTION.md for component-level permissions and attribution. Full historical preprocessing and actual-data end-to-end reproduction are not claimed. No rights to the underlying third-party records are granted by this archive.


For an independently acquired and authorised demand-side input table, `python code/run_baseline.py --inputs baseline_inputs.csv --output baseline_replayed.csv` replays H1/E/V1 and B only. No proximity data are needed. This entry point does not generate R, HAAUs or resource scenarios.
