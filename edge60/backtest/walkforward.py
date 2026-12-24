"""Predict each season from earlier seasons only, for closing and opening lines. Usage: python3 backtest/walkforward.py"""
import sys,os,json;sys.path[:0]=[os.getcwd(),'models']
import numpy as np,pandas as pd,yaml,time
from scipy.optimize import nnls
import candidates as C
cfg=yaml.safe_load(open('config.yaml'));D=pd.read_parquet('data/table.parquet').sort_values(['date','game_id']).reset_index(drop=True);S=json.load(open('data/feature_sets.json'));out=[]
for tm in('close','open'):
    w='c' if tm=='close' else 'o';d=D.copy()
    sp=d.sp_c if w=='c' else d.sp_o.where(d.season>=2024,d.sp_c);to=d.tot_c if w=='c' else d.tot_o.where(d.season>=2024,d.tot_c);d['mkt_margin']=-sp;d['mkt_total']=to
    for mk,k in(('margin','margin'),('total','total')):
        hist=[]
        for s in range(cfg['timing'][tm]['first_oos'],2028):
            t0=time.time();ok=d['mkt_'+k].notna();a,b=d[ok&(d.season<s)],d[ok&(d.season==s)]
            assert a.date.max()<b.date.min()
            P,sd=C.fit_predict(a,b,mk,S);N=[n for n in P if n not in('A_market','B_efficiency')]
            Z=np.column_stack([P[n] for n in N])
            if hist:
                hx=np.vstack([h[0] for h in hist]);hy=np.concatenate([h[1] for h in hist]);lam=np.sqrt(3*len(hy));W,_=nnls(np.vstack([hx,lam*np.eye(len(N))]),np.r_[hy,np.zeros(len(N))])   # shrunk toward 'no edge'
            else: W=np.full(len(N),1/len(N))
            P['F_ensemble']=Z@W;hist.append((Z,(b[k]-b['mkt_'+k]).values));q=pd.DataFrame(P,index=b.index);q.insert(0,'game_id',b.game_id);q=q.assign(timing=tm,market=mk,season=s,sd=sd,date=b.date);out.append(q)
            r=(b[k]-b['mkt_'+k]).values;print(tm,mk,s,len(a),len(b),f'{time.time()-t0:.0f}s','slope of result on shift:',{n:round(float((P[n]@r)/(P[n]@P[n]+1e-9)),2) for n in('B_efficiency','B_efficiency_shrunk','E_ridge','E_lightgbm','E_catboost','F_ensemble')},'ens w',dict(zip([n[:6] for n in N],W.round(2))) if s==2027 else '',flush=True)
pd.concat(out).to_parquet('data/shifts.parquet',index=False)
