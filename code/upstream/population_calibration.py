"""Reconstructed functional adaptation of district-specific band calibration. Original 09 script is retained privately. Not a recovered original runtime."""
import numpy as np
def calibrate_band(values, district_ids, factors):
    out=np.zeros_like(values,dtype="float32")
    for district_id,factor in factors.items():
        if not np.isfinite(factor) or factor<0: raise ValueError("Invalid factor")
        mask=district_ids==district_id
        out[mask]=values[mask].astype("float32")*factor
    return out
