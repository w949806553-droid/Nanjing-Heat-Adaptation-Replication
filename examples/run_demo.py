"""Synthetic test only. Generates all input data from scratch; no real study rows."""
from pathlib import Path
import argparse, json, subprocess, sys
import numpy as np, pandas as pd, geopandas as gpd
from shapely.geometry import box, Point
from importlib import metadata
p=argparse.ArgumentParser(); p.add_argument('--output',type=Path,required=True); a=p.parse_args(); o=a.output.resolve();o.mkdir(parents=True,exist_ok=False)
root=Path(__file__).resolve().parents[1]; rng=np.random.default_rng(113)
rec=[]
for r in range(12):
 for c in range(12):
  ages=rng.uniform(10,80,4); x=400000+200*c;y=4500000+200*r
  rec.append(dict(grid_id=f'DEMO_{r:02d}_{c:02d}',row=r,col=c,thermal_district='SYNTHETIC',total_pop=float(sum(ages)),age0_14=ages[0],age15_59=ages[1],age60_64=ages[2],age65plus=ages[3],lst_med_25_q1=float(25+r*.9+c*.3+rng.random()),lst_med_22_q1=float(24+r*.6+c*.4+rng.random()),ndvi_2025=float(rng.uniform(.1,.8)),ndbi_2025=float(rng.uniform(-.3,.5)),geometry=box(x,y,x+200,y+200)))
g=gpd.GeoDataFrame(rec,crs='EPSG:32650');g.loc[0,'lst_med_25_q1']=np.nan;g.loc[1,'lst_med_22_q1']=np.nan;g.to_file(o/'demo_grid.gpkg',driver='GPKG',index=False)
poi=gpd.GeoDataFrame({'first_scenario':['S1','S1','S2','S2']},geometry=[Point(400250,4500250),Point(400800,4500800),Point(400100,4501000),Point(401200,4500400)],crs=g.crs);poi.to_file(o/'demo_points.gpkg',driver='GPKG',index=False)
pd.DataFrame({'HAAU_ID':['DEMO_A','DEMO_B','DEMO_C','DEMO_D'],'D1':[.1,.9,.9,.9],'D2':[.1,1.0,.1,.1],'D4':[0,0,-.1,.1]}).to_csv(o/'demo_components.csv',index=False)
r=subprocess.run([sys.executable,str(root/'code/run_core.py'),'--grid',str(o/'demo_grid.gpkg'),'--points',str(o/'demo_points.gpkg'),'--output',str(o/'model')],check=True,capture_output=True,text=True); result=json.loads(r.stdout)
subprocess.run([sys.executable,str(root/'code/classify.py'),'--components',str(o/'demo_components.csv'),'--output',str(o/'classification.csv')],check=True)
f=pd.read_csv(o/'model/scenario_flags_private.csv'); assert len(f)==144 and f['count'].notna().sum()==142 and result['valid']==143 and result['common']==142
assert len(pd.read_csv(o/'model/scenario_summary.csv'))==15; assert list(pd.read_csv(o/'classification.csv').final_profile)==['P-E','P-A Augmentation','P-B Verification','P-C Mitigation']
sys.path.insert(0,str(root/'code'));from evidence_helpers import spatial_medoid,equal_ring_contrast
from screening_classify import classify_poi
from screening_validate import subtype_and_access,validate_one
assert spatial_medoid([9,2],[[0,0],[1,0]])==2;assert spatial_medoid([9,2,8],[[0,0],[3,0],[1,0]])==8
assert equal_ring_contrast(np.arange(10)+30,30)==4.5
assert classify_poi(pd.Series({'名称':'示例公园','大类':'旅游景点','中类':'公园'}))==('outdoor_green_blue','high')
assert validate_one(pd.Series({'cooling_type':'outdoor_green_blue','subtype':'park_green_space','wc_greenblue_prop':.4,'ndvi_mean':.5}))[0]=='keep_core'
print(json.dumps({'status':'SYNTHETIC_SMOKE_PASS','synthetic_only':True,'model_summary':result,'classifier_expected_labels':4,'helper_assertions':5},indent=2))
