"""Extracted historical functions only. Not a complete or corrected pipeline. See README."""
import pandas as pd
def classify_poi(row: pd.Series) -> tuple[str | None, str | None]:
    name = str(row["名称"])
    major = str(row["大类"])
    mid = str(row["中类"])
    text = f"{name} {major} {mid}"

    outdoor_kw = [
        "公园", "绿地", "广场", "湿地", "滨江", "风光带", "风景区", "景区",
        "玄武湖", "莫愁湖", "月牙湖", "紫金山", "清凉山", "植物园", "动物园",
    ]
    water_kw = ["湖", "河", "水库", "湿地", "滨水", "滨江"]
    indoor_kw = ["图书馆", "博物馆", "文化宫", "文化馆", "科技馆", "美术馆", "会展", "展览"]
    public_service_kw = ["党群服务", "社区服务", "街道办", "居委会", "便民服务", "公共事业"]
    exclude_facility_kw = [
        "停车场", "售楼", "售楼部", "游客中心", "服务站", "运营", "管理处", "票务",
        "入口", "出口", "码头", "驿站", "营业厅", "供电", "分拣", "超市", "商店",
    ]

    if major == "旅游景点" and mid in {"公园", "广场", "植物园", "动物园", "景点"}:
        if any(k in text for k in exclude_facility_kw):
            return None, None
        if any(k in text for k in outdoor_kw):
            return "outdoor_green_blue", "high"
        if mid in {"公园", "广场", "植物园", "动物园"}:
            return "outdoor_green_blue", "medium"
        return "outdoor_scenic_candidate", "low"

    if major in {"旅游景点", "休闲娱乐"} and any(k in text for k in outdoor_kw):
        if any(k in text for k in exclude_facility_kw):
            return None, None
        return "outdoor_green_blue", "medium"

    if any(k in text for k in water_kw) and major in {"旅游景点", "休闲娱乐"}:
        if any(k in text for k in exclude_facility_kw):
            return None, None
        return "outdoor_green_blue", "medium"

    if major == "科教文化" and (mid in {"图书馆", "博物馆", "文化宫", "科技馆", "美术展览", "会展展览"} or any(k in text for k in indoor_kw)):
        return "indoor_public_cooling", "medium"

    if major in {"生活服务", "政府机构"} and any(k in text for k in public_service_kw):
        if any(k in text for k in exclude_facility_kw):
            return None, None
        return "indoor_public_cooling", "low"

    if major == "生活服务" and mid == "公厕":
        return "support_toilet", "medium"

    return None, None
