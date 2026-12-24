"""Train on past seasons, predict the current one. Usage: python3 model/predict.py <work_dir>"""
import sys,json,os
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import pandas as pd,stage2 as s
from scipy.stats import norm
W=sys.argv[1];F=pd.read_parquet(f'{W}/features.parquet');cfg=json.load(open('model/config_v3.json'))
X,T,G=s.build(F);c=cfg['features'];a=(F.season<2027)&F.played.astype(bool);b=F.season==2027
out=F[b].copy();out['m3']=s.Blend(.5).fit(X.loc[a,c],F.margin[a].values).predict(X.loc[b,c]);out['t3']=s.Blend(.5).fit(T[a],F.total[a].values).predict(T[b]);out['p3']=norm.cdf(out.m3/cfg['sigma'])
out.to_parquet(f'{W}/pred.parquet');print('predicted',len(out),'games; played',int(out.played.sum()))
