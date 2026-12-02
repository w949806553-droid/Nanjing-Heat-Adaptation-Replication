"""AST-extracted historical functions. Not an end-to-end replay; supply lawful inputs. See module notes."""
import numpy as np
import pandas as pd
import geopandas as gpd
import rasterio
from rasterio.features import rasterize

def clean_array(arr: np.ndarray) -> np.ndarray:
    arr = arr.astype("float32", copy=False)
    arr[~np.isfinite(arr)] = 0
    arr[arr < 0] = 0
    return arr

def zonal_sum_from_stack(stack_tif: Path, zones: gpd.GeoDataFrame, zone_name_col: str) -> pd.DataFrame:
    with rasterio.open(stack_tif) as src:
        zones = zones.to_crs(src.crs)
        rows = []
        for _, row in zones.iterrows():
            geom = row.geometry
            if geom is None or geom.is_empty:
                continue
            zone_mask = rasterize(
                [(geom, 1)],
                out_shape=(src.height, src.width),
                transform=src.transform,
                fill=0,
                default_value=1,
                dtype="uint8",
                all_touched=False,
            ).astype(bool)
            record = {"district": str(row[zone_name_col])}
            for idx, (_, _, band_name) in enumerate(BANDS, start=1):
                arr = src.read(idx)
                record[f"aspect_{band_name}"] = float(arr[zone_mask].sum())
            rows.append(record)
    return pd.DataFrame(rows)

def add_error_columns(df: pd.DataFrame) -> pd.DataFrame:
    pairs = [
        ("total_pop", "official_total_pop"),
        ("age0_14", "official_age0_14"),
        ("age15_59", "official_age15_59"),
        ("age60_64", "official_age60_64"),
        ("age65plus", "official_age65plus"),
    ]
    for suffix, official_col in pairs:
        aspect_col = f"aspect_{suffix}"
        diff_col = f"diff_{suffix}"
        pct_col = f"diff_pct_{suffix}"
        df[diff_col] = df[aspect_col] - df[official_col]
        df[pct_col] = np.where(df[official_col] != 0, df[diff_col] / df[official_col], np.nan)
    return df
