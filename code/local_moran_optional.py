"""Reconstructed portable excerpt of archived Local Moran replay; not run in B3.2.
Requires compatible libpysal/esda versions supporting the original alternative argument.
Use the original grid order; exclude Queen islands before inference. Only B and R.
"""
import numpy as np
import pandas as pd
from libpysal.weights import Queen
from esda import Moran_Local
from statsmodels.stats.multitest import multipletests

def replay(grid):
    work=grid.loc[grid.valid_main_2025.astype(bool)].reset_index(drop=True)
    w0=Queen.from_dataframe(work,use_index=True)
    work=work.drop(index=list(w0.islands)).reset_index(drop=True)
    w=Queen.from_dataframe(work,use_index=True); w.transform='r'
    assert not w.islands
    out=pd.DataFrame({'grid_id':work.grid_id})
    for field,prefix in [('Baseline','B'),('Residual','R')]:
        x=work[field].to_numpy(float); np.random.seed(20260720)
        ml=Moran_Local(x,w,transformation='r',permutations=999,n_jobs=1,keep_simulations=True,seed=20260720,island_weight=0,alternative='two-sided')
        q=multipletests(ml.p_sim,alpha=.05,method='fdr_bh')[1]
        z=(x-x.mean())/x.std(ddof=0); lag=w.sparse@z
        quad=np.where((z>0)&(lag>0),1,np.where((z<0)&(lag>0),2,np.where((z<0)&(lag<0),3,4)))
        out[prefix+'_local_I']=ml.Is; out[prefix+'_p_sim']=ml.p_sim; out[prefix+'_q_bh']=q
        out[prefix+'_class']=np.where(q<.05,np.array(['','HH','LH','LL','HL'])[quad],'Not significant')
    return out
