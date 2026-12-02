"""Apply the archived 27-combination classifier to user-supplied component-level D1/D2/D4."""
import argparse
from pathlib import Path
from collections import Counter
import pandas as pd
import numpy as np
p=argparse.ArgumentParser();p.add_argument('--components',required=True);p.add_argument('--output',required=True);a=p.parse_args();t=pd.read_csv(Path(__file__).resolve().parent.parent/'classifier_thresholds.csv');d=pd.read_csv(a.components);out=[]
if len(t)!=27 or not np.isfinite(t[["t1","t2","t4"]].to_numpy(float)).all(): raise ValueError("Expected 27 finite threshold combinations")
if not d.HAAU_ID.is_unique or d.HAAU_ID.isna().any() or not np.isfinite(d[["D1","D2","D4"]].to_numpy(float)).all(): raise ValueError("Unique HAAU IDs and finite D1/D2/D4 required")
labels={"P-A":"P-A Augmentation","P-B":"P-B Verification","P-C":"P-C Mitigation","P-E":"P-E"}
for r in d.itertuples():
 classes=np.select([r.D1<t.t1,r.D2>=t.t2,r.D4<=t.t4],['P-E','P-A','P-B'],default='P-C');c=Counter(classes);mode,n=c.most_common(1)[0];s=n/27;st='Stable' if s>=.8 else ('High sensitivity' if s<.6 or len(c)>=3 else 'Moderate sensitivity');out.append({'HAAU_ID':r.HAAU_ID,**{k:c[k] for k in ('P-A','P-B','P-C','P-E')},'Sm':s,'stability':st,'final_profile':labels[mode] if st=='Stable' else 'Sensitive'})
with open(a.output,'x') as f:pd.DataFrame(out).to_csv(f,index=False)
