import sys,os,json;sys.path[:0]=[os.getcwd(),'models']
import numpy as np,pandas as pd,core as c,candidates as C
from scipy.stats import norm
B=pd.read_parquet('data/bets_all.parquet');S=pd.read_parquet('data/selections.parquet');D=pd.read_parquet('data/table.parquet').set_index('game_id');V=pd.read_parquet('data/features_v3.parquet').set_index('game_id')
R=lambda z:dict(n=len(z),win=round((z.u>0).sum()/max((z.u!=0).sum(),1),3),roi=round(z.u.mean(),3),ci=tuple(round(v,3) for v in c.boot(z.u,z.date,1000)))
rows=[];add=lambda t,k,z:(rows.append(dict(test=t,rule=k,**R(z))),print(t,'|',k,R(z)))
A=B[(B.season>=2026)]
print('--- every candidate after development, EV>=3%, no picking')
P=A[(A.ev>=.03)&~A.cand.isin(['A_market','B_efficiency'])].groupby(['timing','model','cand']).u.agg(['size','mean']).round(3)['mean'].unstack();print(P.to_string())
print('all bets, no model (cost of the vig):',{k:round(z.u.mean(),3) for k,z in B[B.cand=='A_market'].groupby('timing')})
for (m,t) in(('EDGE-S1','open'),('EDGE-S2','open'),('EDGE-T1','open'),('EDGE-T2','open'),('EDGE-S2','close')):
    g=S[(S.model==m)&(S.timing==t)&(S.season>=2026)];k=f'{m}/{t}';f=V.loc[g.game_id];rest=np.minimum(f.rest_h.values,f.rest_a.values);add('after development',k,g);add('both teams rested 2+ days',k,g[rest>=2]);add('a team played yesterday',k,g[rest<2])
    if t=='open':
        d=D.loc[g.game_id]
        for h in(.5,1.): z=g.copy();z['u']=c.settle(z.x-h,z.odds);add(f'number {h} worse than opener',k,z)
        sg=np.where(g.side=='home',1,-1) if m[5]=='S' else np.where(g.side=='over',1,-1)
        xx=(d.margin.values*sg+d.sp_c.values*sg) if m[5]=='S' else sg*(d.total.values-d.tot_c.values);od=np.where(sg==1,d.ph_c if m[5]=='S' else d.po_c,d.pa_c if m[5]=='S' else d.pu_c);z=g.copy();z['u']=c.settle(xx,od);z=z[z.u.notna()];add('same picks bet at the closing line',k,z)
# placebo: scramble the model's opinion across games within a season
T=json.load(open('data/feature_sets.json'));d=D.reset_index().sort_values(['date','game_id'])
for mk,k in(('margin','sp'),('total','tot')):
    q=d.copy();q['mkt_'+mk]=(-1 if mk=='margin' else 1)*q[k+'_o'].where(q.season>=2024,q[k+'_c']);q=q[q['mkt_'+mk].notna()];a,b=q[q.season<2026],q[q.season>=2026].copy();real=C.fit_predict(a,b,mk,T);o1,o2=('ph_o','pa_o') if mk=='margin' else ('po_o','pu_o');rg=np.random.default_rng(1)
    def go(sh):
        p=norm.cdf(norm.ppf(c.novig(b[o1],b[o2]))+sh/real[1]);e1,e2=c.ev(p,1-p,b[o1]),c.ev(1-p,p,b[o2]);r=(b[mk]-b['mkt_'+mk]).values;s=e1>e2;u=np.where(s,c.settle(r,b[o1]),c.settle(-r,b[o2]));kp=np.maximum(e1,e2)>=.03;kp&=np.isfinite(u);return u[kp]
    for n in('E_ridge','E_logistic','E_lightgbm'):
        pl=[go(rg.permutation(real[0][n])).mean() for _ in range(200)];x=go(real[0][n]);print(f'placebo {mk} {n}: real {x.mean():+.3f} (n {len(x)}) scrambled mean {np.mean(pl):+.3f}, best of 200 {max(pl):+.3f}');rows.append(dict(test='placebo (scrambled model)',rule=f'{mk}/{n}/open',n=len(x),roi=round(x.mean(),3),win=np.nan,ci=(round(np.percentile(pl,2.5),3),round(np.percentile(pl,97.5),3))))
pd.DataFrame(rows).to_csv('reports/robustness.csv',index=False)
