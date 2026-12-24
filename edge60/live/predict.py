"""Morning step: fit the locked opening-line rules on past seasons and write each upcoming game's shift. Usage: python3 edge60/live/predict.py <work_dir>"""
import sys,os,json,subprocess
H=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));sys.path[:0]=[H,H+'/models']
import pandas as pd,candidates as C
W=sys.argv[1];subprocess.run([sys.executable,H+'/features/build.py',f'{W}/features.parquet',H+'/data/odds.parquet',f'{W}/games.parquet',f'{W}/edge_table.parquet','--upcoming'],check=True)
D=pd.read_parquet(f'{W}/edge_table.parquet');S=json.load(open(f'{W}/feature_sets.json'));up=D[(D.season==2027)&~D.played.astype(bool)].copy();tr=D[D.played.astype(bool)&(D.season<2027)].copy()
rules=json.load(open(H+'/live/locked_rules.json'))['rules'];live=json.load(open('data/lines.json')) if os.path.exists('data/lines.json') else {};out={}
tr['mkt_margin']=-tr.sp_o.where(tr.season>=2024,tr.sp_c);tr['mkt_total']=tr.tot_o.where(tr.season>=2024,tr.tot_c)
import numpy as np,pickle
# the shift depends on the posted number, so it is worked out on a grid of numbers and looked up when a line appears
def grid(k,base,step,half):
    a=tr[tr['mkt_'+k].notna()];rep=[]
    for d in np.arange(-half,half+.01,step): z=up.copy();z['mkt_'+k]=np.round((z[base]+d)*2)/2;z['_d']=d;rep.append(z)
    q=pd.concat(rep);P,sd=C.fit_predict(a,q,k,S,trees=False);return q,P,sd
if len(up):
    for k,base,st,hf in(('margin','base_m',1.,14.),('total','base_t',2.,24.)):
        q,P,sd=grid(k,base,st,hf);use=sorted({r['candidate'] for r in rules if ('total' if r['market']=='total' else 'margin')==k})
        for i,g in enumerate(zip(q.game_id,q['mkt_'+k])):
            e=out.setdefault(str(int(g[0])),{}).setdefault(k,dict(sd=round(sd,3),num=[],shift={c:[] for c in use}));e['num'].append(float(g[1]))
            for c in use: e['shift'][c].append(round(float(P[c][i]),3))
json.dump(out,open('data/edge60_shifts.json','w'));print('EDGE60 shifts for',len(out),'games')
