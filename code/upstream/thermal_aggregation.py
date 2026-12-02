"""AST-extracted historical functions. Not an end-to-end replay; supply lawful inputs. See module notes."""
import numpy as np
import pandas as pd
import geopandas as gpd
import rasterio
from rasterio.features import rasterize
from pathlib import Path

def raster_grid_index(grid: gpd.GeoDataFrame, template: Path) -> tuple[np.ndarray, np.ndarray, rasterio.Affine]:
    with rasterio.open(template) as ds:
        labels = rasterize(
            ((geom, i) for i, geom in enumerate(grid.geometry)), out_shape=(ds.height, ds.width), transform=ds.transform,
            fill=-1, dtype="int32", all_touched=False,
        )
        total = np.bincount(labels[labels >= 0], minlength=len(grid)).astype(float)
        return labels, total, ds.transform

def group_mean_count(values: np.ndarray, labels: np.ndarray, n: int, predicate=None) -> tuple[np.ndarray, np.ndarray]:
    valid = (labels >= 0) & np.isfinite(values)
    if predicate is not None: valid &= predicate(values)
    ids, vals = labels[valid], values[valid].astype(float)
    cnt = np.bincount(ids, minlength=n).astype(float)
    sums = np.bincount(ids, weights=vals, minlength=n)
    mean = np.divide(sums, cnt, out=np.full(n, np.nan), where=cnt > 0)
    return mean, cnt

def group_quantiles(values: np.ndarray, labels: np.ndarray, n: int) -> tuple[np.ndarray, np.ndarray]:
    valid = (labels >= 0) & np.isfinite(values) & (values > 0)
    s = pd.Series(values[valid].astype(float), index=labels[valid])
    q = s.groupby(level=0).quantile([.1, .5]).unstack(level=1).reindex(range(n))
    return q.get(.1, pd.Series(np.nan, index=range(n))).to_numpy(), q.get(.5, pd.Series(np.nan, index=range(n))).to_numpy()

def group_mode_doy(values: np.ndarray, labels: np.ndarray, n: int) -> np.ndarray:
    valid = (labels >= 0) & (values > 0)
    ids, doys = labels[valid].astype(np.int64), values[valid].astype(np.int64)
    key = ids * 400 + doys
    unique, counts = np.unique(key, return_counts=True)
    gids, vals = unique // 400, unique % 400
    frame = pd.DataFrame({"grid": gids, "doy": vals, "count": counts}).sort_values(["grid", "count", "doy"], ascending=[True, False, True])
    best = frame.drop_duplicates("grid").set_index("grid").doy
    out = np.full(n, np.nan); out[best.index.to_numpy(dtype=int)] = best.to_numpy(dtype=float)
    return out

def fields_from_core(path: Path, labels: np.ndarray, total_pixels: np.ndarray, n: int, fields: dict[str, str]) -> dict[str, np.ndarray]:
    out = {}
    with rasterio.open(path) as ds:
        indices = {name: i + 1 for i, name in enumerate(ds.descriptions)}
        for band_name, out_name in fields.items():
            if band_name not in indices: raise KeyError(f"{band_name} absent from {path}")
            mean, count = group_mean_count(ds.read(indices[band_name]), labels, n)
            out[out_name] = mean
            out[out_name + "__valid_pixel_count"] = count
            out[out_name + "__coverage"] = np.divide(count, total_pixels, out=np.full(n, np.nan), where=total_pixels > 0)
    return out

def fields_from_qc(path: Path, labels: np.ndarray, n: int, prefix: str) -> dict[str, np.ndarray]:
    with rasterio.open(path) as ds:
        indices = {name: i + 1 for i, name in enumerate(ds.descriptions)}
        obs = ds.read(indices["VALID_OBS_COUNT"])
        doy = ds.read(indices["SOURCE_DOY_HIGHEST_VALID"])
    obs_mean, _ = group_mean_count(obs, labels, n, predicate=lambda x: x > 0)
    p10, med = group_quantiles(obs, labels, n)
    return {f"obs_mean_{prefix}": obs_mean, f"obs_med_{prefix}": med, f"obs_p10_{prefix}": p10, f"doy_mode_{prefix}": group_mode_doy(doy, labels, n)}

def norm_2_98(s: pd.Series) -> tuple[pd.Series, dict]:
    x = pd.to_numeric(s, errors="coerce")
    lo, hi = x.quantile(.02), x.quantile(.98)
    result = (x.clip(lo, hi) - lo) / (hi - lo) if hi > lo else x * 0
    return result, {"raw_p2": lo, "raw_p98": hi, "clipped_min": result.min() * (hi - lo) + lo if hi > lo else lo,
                    "clipped_max": result.max() * (hi - lo) + lo if hi > lo else hi, "valid_n": int(x.notna().sum()),
                    "formula": "clip(x,P2,P98); (clipped-P2)/(P98-P2)"}
