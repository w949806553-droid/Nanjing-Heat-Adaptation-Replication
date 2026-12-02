# Upstream code and limitations
`code/upstream/` contains historical function extracts and a reconstructed band-calibration helper. These are method evidence, not a complete historic run. `historical_raster_aggregation.py` describes the old 2022 attachment process; never use those optical columns as 2025 inputs. Thermal aggregation requires original QA rasters; the reconstructed GEE script is a separate 2025 path. Raw acquisition, full coordinate conversion history, original boundary/census permissions and historical park pixel-extraction script remain unresolved. MAUP, governance, point/polygon and revised park extraction scripts are privately staged for review. No new upstream analysis was executed here.


`code/run_baseline.py` is a new independent H1/E/V1-only replay helper. It was tested against the held real demand-side candidate. No candidate data table is distributed with this package.
