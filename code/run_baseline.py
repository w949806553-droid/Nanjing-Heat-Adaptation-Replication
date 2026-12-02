"""Revision-new partial replay of Baseline H1/E/V1 only, using lawfully obtained demand-side inputs. No proximity or resource data required. This is not full model replay."""
import argparse
from pathlib import Path
import pandas as pd
import numpy as np

def baseline(data):
    fields=["grid_id","valid_main_2025","lst_med_25_q1","total_pop","age0_14","age15_59","age60_64","age65plus"]
    d=data[fields].copy()
    if not d.grid_id.is_unique or d.grid_id.isna().any(): raise ValueError("Unique non-missing grid_id required")
    if not d.valid_main_2025.isin([True,False,0,1]).all(): raise ValueError("Invalid support mask")
    mask=d.valid_main_2025.astype(bool)
    if not np.isfinite(d.loc[mask,fields[2:]].to_numpy(float)).all(): raise ValueError("Missing/non-finite valid inputs")
    age=d[["age0_14","age15_59","age60_64","age65plus"]].sum(axis=1,min_count=4)
    if (age[mask]<=0).any() or (d.loc[mask,fields[3:]]<0).any().any(): raise ValueError("Invalid population")
    def norm(x):
        x=x.where(mask); lo,hi=x.quantile([.02,.98])
        if not np.isfinite([lo,hi]).all() or hi<=lo: raise ValueError("Invalid normalization range")
        return (x.clip(lo,hi)-lo)/(hi-lo)
    h=norm(d.lst_med_25_q1);e=norm(np.log1p(d.total_pop));v=norm(d.age65plus/age)
    b=np.cbrt(h*e*v).where(mask)
    return pd.DataFrame({"grid_id":d.grid_id,"H_norm":h,"E_norm":e,"V_norm":v,"Baseline":b,"top20_B":b.rank(method="average",pct=True).ge(.8).where(mask)})

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--inputs",required=True,type=Path);p.add_argument("--output",required=True,type=Path);a=p.parse_args()
    result=baseline(pd.read_csv(a.inputs))
    with a.output.open("x") as f: result.to_csv(f,index=False)
