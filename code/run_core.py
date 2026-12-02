"""Run the reference and 15 alternatives from user-supplied 200 m retained grid and S1/S2 point classes. No data bundled."""
from pathlib import Path
import argparse,json
import numpy as np,pandas as pd,geopandas as gpd
from scipy.spatial import cKDTree
from core_model import build_model,haau,topmask,jaccard
p=argparse.ArgumentParser();p.add_argument('--grid',type=Path,required=True);p.add_argument('--points',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
d=gpd.read_file(a.grid).reset_index(drop=True);poi=gpd.read_file(a.points);assert d.crs.to_epsg()==poi.crs.to_epsg()==32650;assert d.grid_id.is_unique;assert not poi.empty and poi.geometry.geom_type.eq('Point').all()
if not {"ndvi_2025","ndbi_2025"}.issubset(d.columns):
 raise ValueError("Explicit ndvi_2025 and ndbi_2025 required; legacy same-name fields are not automatically accepted")
assert set(poi.first_scenario)=={'S1','S2'}
xy=np.c_[d.geometry.centroid.x,d.geometry.centroid.y]
near=[]
for k in ('S1','S2'):
 q=poi[poi.first_scenario.eq(k)];near.append(cKDTree(np.c_[q.geometry.x,q.geometry.y]).query(xy)[0])
access={}
for D in (300,450,600):
 c1,c2=[np.maximum(0,1-x/D) for x in near];access[f'S1_Cmax_{D}']=pd.Series(c1);access[f'S2_Cmax_{D}']=pd.Series(np.maximum(c1,c2));access[f'S2_Cunion_{D}']=pd.Series(1-(1-c1)*(1-c2))
main=d.lst_med_25_q1.notna();common=main&d.lst_med_22_q1.notna()&d.ndvi_2025.notna()&d.ndbi_2025.notna()
a.output.mkdir(parents=True,exist_ok=False)
r,_=build_model(d,main,2025,access);h=haau(r,main);r['HAAU_ID']=h['haau_id'];r.drop(columns='geometry').to_csv(a.output/'reference_private.csv',index=False)
pars=[{}, {'year':2022},{'h_variant':'H2'},{'v_variant':'V2'},{'access_key':'S2_Cunion_450'},{'access_key':'S2_Cmax_300'},{'access_key':'S2_Cmax_600'},{'lam':.5},{'lam':2},{'top_share':.15},{'top_share':.25},{'cutoff':.4},{'cutoff':.6},{'mincells':3},{'mincells':8}]
flags=pd.DataFrame({'grid_id':d.grid_id});summary=[]
s00=None; s00_top=None; s00_haau=None
for i,par in enumerate(pars):
 par=par.copy();year=par.pop('year',2025);sel={k:par.pop(k) for k in list(par) if k in ('top_share','cutoff','mincells')};m,_=build_model(d,common,year,access,**par);h0=haau(m,common,**sel);flags[f'S{i:02}']=h0['selected'].astype(int).where(common)
 top=topmask(m.Residual,sel.get('top_share',.20))
 if i==0: s00=m.Residual.copy();s00_top=top.copy();s00_haau=h0['selected'].copy()
 summary.append(dict(scenario=f'S{i:02}',cells=int(h0['selected'].sum()),components=len(h0['kept_groups']),support=int(common.sum()),eligible=int(h0['eligible'].sum()),topset_cells=int(top.sum()),R_spearman=float(m.Residual.corr(s00,method='spearman')),topset_jaccard=jaccard(top,s00_top),HAAU_jaccard=jaccard(h0['selected'],s00_haau)))
flags['count']=flags.iloc[:,1:].sum(axis=1,min_count=15);flags['frequency']=flags['count']/15;flags.to_csv(a.output/'scenario_flags_private.csv',index=False);pd.DataFrame(summary).to_csv(a.output/'scenario_summary.csv',index=False)
b,r0=topmask(r.Baseline,.2),topmask(r.Residual,.2);print(json.dumps(dict(valid=int(main.sum()),common=int(common.sum()),HAAU_cells=int(h['selected'].sum()),HAAUs=len(h['kept_groups']),top_jaccard=jaccard(b,r0),recurrent={str(k):int((flags['count']>=k).sum()) for k in (8,9,10,12)})))
