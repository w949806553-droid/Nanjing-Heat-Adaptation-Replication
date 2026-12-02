"""Extracted historical functions only. Not a complete or corrected pipeline. See README."""
import numpy as np
import geopandas as gpd
from shapely.geometry import box
METRIC_CRS = "EPSG:32650"
def build_grid(boundary: gpd.GeoDataFrame, cell_size: int) -> gpd.GeoDataFrame:
    boundary_metric = boundary.to_crs(METRIC_CRS)
    union = boundary_metric.geometry.union_all()
    minx, miny, maxx, maxy = boundary_metric.total_bounds
    minx = np.floor(minx / cell_size) * cell_size
    miny = np.floor(miny / cell_size) * cell_size
    maxx = np.ceil(maxx / cell_size) * cell_size
    maxy = np.ceil(maxy / cell_size) * cell_size

    records = []
    row = 0
    y = miny
    while y < maxy:
        col = 0
        x = minx
        while x < maxx:
            geom = box(x, y, x + cell_size, y + cell_size)
            if geom.intersects(union):
                records.append(
                    {
                        "grid_id": f"{cell_size}m_{row:04d}_{col:04d}",
                        "row": row,
                        "col": col,
                        "cell_m": cell_size,
                        "geometry": geom,
                    }
                )
            x += cell_size
            col += 1
        y += cell_size
        row += 1
    return gpd.GeoDataFrame(records, crs=METRIC_CRS)
