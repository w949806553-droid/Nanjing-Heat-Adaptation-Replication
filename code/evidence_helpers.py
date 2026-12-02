"""Portable helper functions reconstructed from the C17-A approved evidence replay.
These functions do not supply a candidate inventory, linked entity roster or raster extraction.
"""
import numpy as np
from scipy.spatial.distance import cdist

def spatial_medoid(ids, xy):
    ids=np.asarray(ids,dtype=np.int64); xy=np.asarray(xy,dtype=float)
    if len(ids)==0 or xy.shape!=(len(ids),2) or len(set(ids))!=len(ids) or not np.isfinite(xy).all():
        raise ValueError("Unique numeric IDs and finite projected coordinates required")
    order=np.argsort(ids); ids=ids[order]; xy=xy[order]
    sums=cdist(xy,xy).sum(axis=0)
    return int(ids[np.flatnonzero(np.isclose(sums,sums.min(),atol=1e-9,rtol=0))[0]])

def equal_ring_contrast(ring_medians, park_median):
    r=np.asarray(ring_medians,dtype=float)
    if r.shape!=(10,) or not np.isfinite(r).all() or not np.isfinite(park_median):
        raise ValueError("Ten finite 30 m annulus medians and one park median required")
    return float(np.median(r)-park_median)
