"""Extracted historical functions only. Not a complete or corrected pipeline. See README."""
import numpy as np
import pandas as pd
def contains_any(text: str, keywords: list[str]) -> bool:
    return any(k in text for k in keywords)

def subtype_and_access(row: pd.Series) -> tuple[str, str, str]:
    name = str(row.get("name", ""))
    major = str(row.get("major", ""))
    mid = str(row.get("mid", ""))
    text = f"{name} {major} {mid}"

    if row["cooling_type"] == "support_toilet":
        return "public_toilet", "support_only", "water_toilet_support"
    if contains_any(text, ["玄武湖", "莫愁湖", "月牙湖", "湖", "河", "江", "湿地", "滨水"]):
        return "blue_space_or_waterfront", "open_public_or_unknown", "water_evaporative_cooling"
    if contains_any(text, ["公园", "绿地", "植物园", "动物园", "风光带", "景区", "风景区"]):
        return "park_green_space", "open_public_or_conditional", "vegetation_shade_cooling"
    if contains_any(text, ["广场"]):
        return "public_square", "open_public_or_unknown", "shade_or_open_space"
    if contains_any(text, ["图书馆", "博物馆", "文化", "美术馆", "科技馆", "会展", "展览"]):
        return "cultural_public_indoor", "semi_public", "air_conditioned_shelter"
    if contains_any(text, ["社区", "党群", "街道", "便民", "居委"]):
        return "community_service_indoor", "semi_public_or_conditional", "air_conditioned_shelter"
    return "other_candidate", "unknown", "unknown"

def validate_one(row: pd.Series) -> tuple[str, str, str, float]:
    cooling_type = row["cooling_type"]
    subtype = row["subtype"]
    confidence = row.get("confidence", "")
    greenblue = float(row.get("wc_greenblue_prop", 0) or 0)
    green = float(row.get("wc_green_prop", 0) or 0)
    water = float(row.get("wc_blue_prop", 0) or 0)
    built = float(row.get("wc_built_prop", 0) or 0)
    ndvi = float(row.get("ndvi_mean", np.nan))
    ndbi = float(row.get("ndbi_mean", np.nan))
    lst = float(row.get("lst_c_mean", np.nan))

    if cooling_type == "support_toilet":
        return "keep_support", "C", "Public toilet is retained only as a support facility, not as a core cooling space.", 0.20

    if cooling_type == "indoor_public_cooling":
        if subtype in {"cultural_public_indoor", "community_service_indoor"}:
            if confidence == "low":
                return "manual_check", "C", "Indoor public service point has plausible cooling function but needs access/opening verification.", 0.45
            return "keep_support", "B", "Indoor public or semi-public facility is retained as heat-shelter candidate.", 0.60
        return "manual_check", "C", "Indoor candidate has weak type evidence and needs manual access verification.", 0.35

    if cooling_type == "outdoor_green_blue":
        if subtype == "blue_space_or_waterfront":
            if water >= 0.03 or greenblue >= 0.20:
                return "keep_core", "A", "Waterfront/blue-space POI is supported by nearby water or green-blue land-cover evidence.", 1.00
            return "manual_check", "C", "Waterfront name is not strongly supported by the containing grid; point may be offset or access may be weak.", 0.55

        strong_green = (greenblue >= 0.25 and ndvi >= 0.30) or (green >= 0.20 and ndvi >= 0.35)
        conflict_hard = greenblue < 0.08 and ndvi < 0.25 and built > 0.70
        hard_square = subtype == "public_square" and built > 0.65 and ndvi < 0.25

        if strong_green:
            return "keep_core", "A", "Outdoor green/blue POI is consistent with WorldCover green-blue proportion and NDVI.", 1.00
        if conflict_hard or hard_square:
            return "downgrade", "D", "Outdoor POI lies in a highly built-up and low-NDVI grid; likely hard square, offset point, or weak cooling function.", 0.35
        if greenblue >= 0.12 or ndvi >= 0.28 or ndbi < 0:
            return "keep_core", "B", "Outdoor POI has moderate green-blue or vegetation evidence.", 0.80
        if np.isfinite(lst) and lst >= 52 and greenblue < 0.10:
            return "manual_check", "D", "Outdoor POI is in high-LST and low-green grid; cooling role is uncertain.", 0.30
        return "manual_check", "C", "Outdoor POI type is plausible but remote-sensing evidence is weak or mixed.", 0.55

    return "manual_check", "D", "Unknown candidate type.", 0.20
