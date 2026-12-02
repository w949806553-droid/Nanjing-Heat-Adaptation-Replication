"""Core model functions extracted without changing their calculation from the retained model. Inputs must be lawfully obtained."""
import numpy as np
import pandas as pd
import geopandas as gpd
LOW,HIGH=.02,.98
GRID_HA=4.0

def require(ok,msg):
    if not ok: raise RuntimeError("FORMAL_STOP: "+msg)

def topmask(s,share): return s.rank(method="average",pct=True)>=1-share

def jaccard(a,b):
    u=(a|b).sum();return float((a&b).sum()/u) if u else np.nan

def correlations(a,b):
    q=pd.DataFrame({"a":a,"b":b}).dropna();return len(q),float(q.a.corr(q.b,"pearson")),float(q.a.corr(q.b,"spearman"))

def norm(out,raw,mask,prefix,audit):
    raw=raw.astype(float).where(mask);lo,hi=float(raw.quantile(LOW)),float(raw.quantile(HIGH))
    require(np.isfinite(lo) and np.isfinite(hi) and hi>lo,f"invalid {prefix} normalization range")
    clip=raw.clip(lo,hi);val=(clip-lo)/(hi-lo)
    require(np.isfinite(val.loc[mask]).all() and float(val.loc[mask].min())>=-1e-12 and float(val.loc[mask].max())<=1+1e-12,f"invalid normalized {prefix}")
    out[f"{prefix}_raw"]=raw;out[f"{prefix}_clip"]=clip;out[f"{prefix}_norm"]=val
    audit.append({"variable":prefix,"n":int(mask.sum()),"p02":lo,"p98":hi,"raw_min":float(raw.min()),"raw_max":float(raw.max()),"clip_low_n":int((raw<lo).sum()),"clip_high_n":int((raw>hi).sum())})
    return val

def build_model(d,mask,year,access,h_variant="H1",v_variant="V1",access_key="S2_Cmax_450",lam=1.0):
    """Build a score frame from frozen inputs; rows outside mask remain NoData."""
    cols=["grid_id","row","col","total_pop","age65plus","age0_14","age15_59","age60_64","geometry"]
    if "thermal_district" in d.columns: cols.append("thermal_district")
    o=d[cols].copy();audit=[]
    o["age_group_sum"]=o[["age0_14","age15_59","age60_64","age65plus"]].sum(axis=1,min_count=4);o["age65_share_corrected"]=o.age65plus/o.age_group_sum.where(o.age_group_sum>0)
    lst=d.lst_med_25_q1 if year==2025 else d.lst_med_22_q1;o["LST_raw"]=lst.where(mask)
    h1=norm(o,lst,mask,"H",audit)
    if h_variant=="H2":
        require(year==2025 and {"ndvi_2025","ndbi_2025"}.issubset(d.columns), "H2 requires explicitly versioned 2025 optical inputs")
        ndbi=norm(o,d.ndbi_2025,mask,"NDBI",audit);ndvi=norm(o,d.ndvi_2025,mask,"NDVI",audit)
        o["H2_raw"]=(.6*h1+.2*ndbi+.2*(1-ndvi)).where(mask);o["H2_norm"]=o.H2_raw
    else:
        o["H2_raw"]=np.nan;o["H2_norm"]=np.nan
    e=norm(o,np.log1p(o.total_pop),mask,"E",audit);v1=norm(o,o.age65_share_corrected,mask,"V",audit)
    o["age65_density_per_ha"]=o.age65plus/GRID_HA;vden=norm(o,np.log1p(o.age65_density_per_ha),mask,"V2_density",audit);o["V2_raw"]=(.45*v1+.55*vden).where(mask);v2=norm(o,o.V2_raw,mask,"V2",audit)
    H=h1 if h_variant=="H1" else o.H2_norm;V=v1 if v_variant=="V1" else v2
    o["Baseline"]=np.cbrt(H*e*V).where(mask);o["C_main"]=access[access_key];o["adaptation_gap"]=(1-o.C_main);o["Residual"]=(o.Baseline*(1+lam*o.adaptation_gap)/(1+lam)).where(mask);o["Residual_percentile"]=o.Residual.rank(method="average",pct=True).where(mask)
    require(np.isfinite(o.loc[mask,["H_norm","E_norm","V_norm","Baseline","Residual"]].to_numpy()).all(),"NaN/Inf in main score")
    require(int((o.Residual.loc[mask]>o.Baseline.loc[mask]+1e-12).sum())==0,"Residual exceeds Baseline")
    require(int((o.Residual.loc[mask]<-1e-12).sum())==0,"negative Residual")
    return o,pd.DataFrame(audit)

def components_from_selection(frame,selected,prefix="HAAU"):
    ids={(int(r.row),int(r.col)):r.grid_id for r in frame.loc[selected,["row","col","grid_id"]].itertuples(index=False)};seen=set();groups=[]
    for start in ids:
        if start in seen:continue
        stack=[start];seen.add(start);g=[]
        while stack:
            cell=stack.pop();g.append(ids[cell])
            for dr in (-1,0,1):
                for dc in (-1,0,1):
                    if not(dr or dc):continue
                    n=(cell[0]+dr,cell[1]+dc)
                    if n in ids and n not in seen:seen.add(n);stack.append(n)
        groups.append(sorted(g))
    groups=sorted(groups,key=lambda x:x[0]);mapping={gid:f"{prefix}_{i:03d}" for i,g in enumerate(groups,1) for gid in g}
    return groups,mapping

def haau(frame,mask,top_share=.20,cutoff=.5,mincells=5,prefix="HAAU"):
    pre=mask&(frame.Residual_percentile>=1-top_share)&(frame.C_main<cutoff);groups,mapping0=components_from_selection(frame,pre,"PRE")
    kept=[g for g in groups if len(g)>=mincells];kept=sorted(kept,key=lambda x:x[0]);mapping={gid:f"{prefix}_{i:03d}" for i,g in enumerate(kept,1) for gid in g}
    selected=frame.grid_id.isin(mapping);require(not bool(selected.loc[~mask].any()),"NoData grid selected as HAAU")
    return {"eligible":pre,"selected":selected,"haau_id":frame.grid_id.map(mapping),"pre_groups":groups,"kept_groups":kept,"pre_id":frame.grid_id.map(mapping0),"top_share":top_share,"cutoff":cutoff,"mincells":mincells}

def component_geometry(cells,idfield):
    x=cells[cells[idfield].notna()].copy()
    return x.dissolve(by=idfield,as_index=False) if not x.empty else gpd.GeoDataFrame(columns=[idfield,"geometry"],geometry="geometry",crs=cells.crs)
