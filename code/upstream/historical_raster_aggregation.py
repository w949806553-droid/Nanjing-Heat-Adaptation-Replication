"""AST-extracted historical functions. Not an end-to-end replay; supply lawful inputs. See module notes."""
import numpy as np
import pandas as pd
import geopandas as gpd
import rasterio
from rasterio.windows import Window
from pyproj import Transformer
from pathlib import Path
METRIC_CRS="EPSG:32650"
CONTINUOUS_BANDS=["lst_c","ndvi","ndbi"]
WORLDCOVER_CLASSES={10:"tree",20:"shrub",30:"grass",40:"cropland",50:"built",60:"bare",70:"snow_ice",80:"water",90:"wetland",95:"mangrove",100:"moss_lichen"}

def grid_pixel_index(grid: gpd.GeoDataFrame, xs: np.ndarray, ys: np.ndarray, cell_size: int) -> np.ndarray:
    minx = float(grid.bounds["minx"].min())
    miny = float(grid.bounds["miny"].min())
    row = np.floor((ys - miny) / cell_size).astype("int64")
    col = np.floor((xs - minx) / cell_size).astype("int64")
    keys = pd.MultiIndex.from_arrays([row, col])
    lookup = pd.MultiIndex.from_frame(grid[["row", "col"]])
    return lookup.get_indexer(keys)

def continuous_stats_for_grid(grid: gpd.GeoDataFrame, raster_path: Path, cell_size: int) -> pd.DataFrame:
    with rasterio.open(raster_path) as src:
        grid_m = grid.to_crs(METRIC_CRS)
        transformer = Transformer.from_crs(src.crs, METRIC_CRS, always_xy=True)
        n = len(grid_m)
        stats = {"grid_id": grid_m["grid_id"].to_numpy()}
        for band_idx, band_name in enumerate(CONTINUOUS_BANDS, start=1):
            count = np.zeros(n, dtype="int64")
            total = np.zeros(n, dtype="float64")
            total2 = np.zeros(n, dtype="float64")
            minv = np.full(n, np.inf, dtype="float64")
            maxv = np.full(n, -np.inf, dtype="float64")
            values_by_grid: dict[int, list[np.ndarray]] = {}

            for row0 in range(0, src.height, 512):
                h = min(512, src.height - row0)
                window = Window(0, row0, src.width, h)
                arr = src.read(band_idx, window=window).astype("float64")
                valid = np.isfinite(arr)
                if not valid.any():
                    continue
                rr, cc = np.where(valid)
                vals = arr[rr, cc]
                xs, ys = rasterio.transform.xy(src.window_transform(window), rr, cc, offset="center")
                mx, my = transformer.transform(np.asarray(xs), np.asarray(ys))
                idx = grid_pixel_index(grid_m, mx, my, cell_size)
                keep = idx >= 0
                if not keep.any():
                    continue
                idx = idx[keep]
                vals = vals[keep]

                count += np.bincount(idx, minlength=n)
                total += np.bincount(idx, weights=vals, minlength=n)
                total2 += np.bincount(idx, weights=vals * vals, minlength=n)
                order = np.argsort(idx)
                sorted_idx = idx[order]
                sorted_vals = vals[order]
                split = np.r_[0, np.flatnonzero(np.diff(sorted_idx)) + 1, len(sorted_idx)]
                for a, b in zip(split[:-1], split[1:]):
                    gi = int(sorted_idx[a])
                    vv = sorted_vals[a:b]
                    minv[gi] = min(minv[gi], float(vv.min()))
                    maxv[gi] = max(maxv[gi], float(vv.max()))
                    values_by_grid.setdefault(gi, []).append(vv.astype("float32"))

            mean = np.divide(total, count, out=np.full(n, np.nan), where=count > 0)
            variance = np.divide(total2, count, out=np.full(n, np.nan), where=count > 0) - mean * mean
            variance = np.where(variance < 0, 0, variance)
            std = np.sqrt(variance)
            median = np.full(n, np.nan, dtype="float64")
            for gi, chunks in values_by_grid.items():
                median[gi] = float(np.median(np.concatenate(chunks)))

            stats[f"{band_name}_valid_px"] = count
            stats[f"{band_name}_mean"] = mean
            stats[f"{band_name}_median"] = median
            stats[f"{band_name}_min"] = np.where(count > 0, minv, np.nan)
            stats[f"{band_name}_max"] = np.where(count > 0, maxv, np.nan)
            stats[f"{band_name}_std"] = std
    return pd.DataFrame(stats)

def worldcover_props_for_grid(grid: gpd.GeoDataFrame, raster_path: Path, cell_size: int) -> pd.DataFrame:
    with rasterio.open(raster_path) as src:
        grid_m = grid.to_crs(METRIC_CRS)
        transformer = Transformer.from_crs(src.crs, METRIC_CRS, always_xy=True)
        n = len(grid_m)
        total = np.zeros(n, dtype="int64")
        class_counts = {code: np.zeros(n, dtype="int64") for code in WORLDCOVER_CLASSES}

        for row0 in range(0, src.height, 512):
            h = min(512, src.height - row0)
            window = Window(0, row0, src.width, h)
            arr = src.read(1, window=window)
            valid = arr > 0
            if not valid.any():
                continue
            rr, cc = np.where(valid)
            vals = arr[rr, cc]
            xs, ys = rasterio.transform.xy(src.window_transform(window), rr, cc, offset="center")
            mx, my = transformer.transform(np.asarray(xs), np.asarray(ys))
            idx = grid_pixel_index(grid_m, mx, my, cell_size)
            keep = idx >= 0
            if not keep.any():
                continue
            idx = idx[keep]
            vals = vals[keep]
            total += np.bincount(idx, minlength=n)
            for code in WORLDCOVER_CLASSES:
                class_counts[code] += np.bincount(idx, weights=(vals == code).astype("int64"), minlength=n).astype("int64")

        rec = {"grid_id": grid_m["grid_id"].to_numpy(), "worldcover_valid_px": total}
        for code, name in WORLDCOVER_CLASSES.items():
            rec[f"wc_{name}_prop"] = np.divide(class_counts[code], total, out=np.full(n, np.nan), where=total > 0)
        green_codes = [10, 20, 30, 90]
        blue_codes = [80]
        green = sum(class_counts[c] for c in green_codes)
        blue = sum(class_counts[c] for c in blue_codes)
        rec["wc_green_prop"] = np.divide(green, total, out=np.full(n, np.nan), where=total > 0)
        rec["wc_blue_prop"] = np.divide(blue, total, out=np.full(n, np.nan), where=total > 0)
        rec["wc_greenblue_prop"] = np.divide(green + blue, total, out=np.full(n, np.nan), where=total > 0)
    return pd.DataFrame(rec)
