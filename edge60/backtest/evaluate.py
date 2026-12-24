"""Turn predictions into hypothetical one-unit bets at recorded odds; choose model+threshold on development seasons; report every period.
Usage: python3 backtest/evaluate.py"""
import sys,os,json;sys.path.insert(0,os.getcwd())
import numpy as np,pandas as pd,yaml,subprocess
from scipy.stats import norm
import core as c
cfg=yaml.safe_load(open('config.yaml'));D=pd.read_parquet('data/table.parquet').set_index('game_id');Q=pd.read_parquet('data/shifts.parquet');rng=cfg['odds_range'];TH=cfg['ev_thresholds'];REPS=cfg['bootstrap_reps']
CAND=[x for x in Q.columns if x[:2] in('A_','B_','C_','D_','E_','F_')]
def side(p0,sh,sd): return norm.cdf(norm.ppf(np.clip(p0,1e-4,1-1e-4))+sh/sd)
B=[]
for (tm,mk),q in Q.groupby(['timing','market']):
    d=D.loc[q.game_id].reset_index();w='c' if tm=='close' else 'o';alt='c'
    for cand in CAND:
        sh=q[cand].values
        if np.isnan(sh).all(): continue
        base=dict(game_id=d.game_id,date=d.date,season=d.season,timing=tm,cand=cand,conf=d.home_conference_id)
        if mk=='margin':
            L=d[f'sp_{w}'].values;q0=c.novig(d[f'ph_{w}'],d[f'pa_{w}']);_,push=c.cover_probs(-L,q.sd.values,-L);pc=side(q0,sh,q.sd.values);qc=c.novig(d.ph_c,d.pa_c)
            for s,sg,o,p,mp in(('home',1,d[f'ph_{w}'].values,pc,q0),('away',-1,d[f'pa_{w}'].values,1-pc,1-q0)):
                ln=L*sg;clv=norm.cdf((ln-d.sp_c.values*sg)/q.sd.values)-.5 if w=='o' else np.nan
                B.append(pd.DataFrame(dict(base,market='spread',model=np.where(ln<0,'EDGE-S1','EDGE-S2'),side=s,line=ln,odds=o,p=p*(1-push),pl=(1-p)*(1-push),mkt_p=mp,x=d.margin.values*sg+ln,clv=clv)))
            m0=c.novig(d[f'mh_{w}'],d[f'ma_{w}']);pm=side(m0,sh,q.sd.values);mc=c.novig(d.mh_c,d.ma_c)
            for s,sg,o,p,mp,cp in(('home',1,d[f'mh_{w}'].values,pm,m0,mc),('away',-1,d[f'ma_{w}'].values,1-pm,1-m0,1-mc)):
                B.append(pd.DataFrame(dict(base,market='moneyline',model=np.where(mp>=.5,'EDGE-M1','EDGE-M2'),side=s,line=0.,odds=o,p=p,pl=1-p,mkt_p=mp,x=d.margin.values*sg,clv=(cp-mp) if w=='o' else np.nan)))
        else:
            L=d[f'tot_{w}'].values;q0=c.novig(d[f'po_{w}'],d[f'pu_{w}']);_,push=c.cover_probs(L,q.sd.values,L);pc=side(q0,sh,q.sd.values)
            for s,sg,o,p,mp in(('over',1,d[f'po_{w}'].values,pc,q0),('under',-1,d[f'pu_{w}'].values,1-pc,1-q0)):
                B.append(pd.DataFrame(dict(base,market='total',model='EDGE-T1' if sg==1 else 'EDGE-T2',side=s,line=L,odds=o,p=p*(1-push),pl=(1-p)*(1-push),mkt_p=mp,x=sg*(d.total.values-L),clv=norm.cdf(sg*(d.tot_c.values-L)/q.sd.values)-.5 if w=='o' else np.nan)))
B=pd.concat(B,ignore_index=True);B=B[B.odds.notna()&B.p.notna()&B.x.notna()&c.eligible(B.odds,rng)];B['ev']=c.ev(B.p,B.pl,B.odds);B['u']=c.settle(B.x,B.odds)
# one selection per game, model and candidate: the better side
B=B.sort_values('ev',ascending=False).drop_duplicates(['timing','cand','model','game_id']).sort_values(['date','game_id'])
B.to_parquet('data/bets_all.parquet',index=False);print('priced sides',len(B))
rows=[]
def per(t,s): z=cfg['timing'][t];return 'development' if s in z['dev'] else ('check_2025_26' if s==z['check'] else 'current_2026_27')
B['period']=[per(t,s) for t,s in zip(B.timing,B.season)]
for (tm,m,cand),g in B.groupby(['timing','model','cand']):
    for th in TH:
        for pr in('development','check_2025_26','current_2026_27'):
            z=g[(g.ev>=th)&(g.period==pr)];rows.append(dict(timing=tm,model=m,candidate=cand,ev_threshold=th,period=pr,**c.summary(z.u,z.odds,z.date,z.p/(z.p+z.pl),z.clv.values,300)))
A=pd.DataFrame(rows);A['roi_t']=A.roi*np.sqrt(A.n)/A.groupby(['timing','model']).roi.transform('size').rpow(1)
A.drop(columns='roi_t').to_csv('reports/all_models_all_thresholds.csv',index=False)
# lock rule on development only: enough bets, then highest ROI per unit of uncertainty
dv=A[(A.period=='development')&(A.n>=cfg['min_dev_selections'])&~A.candidate.isin(['A_market'])].copy();dv['score']=dv.roi*np.sqrt(dv.n);pick=dv.sort_values('score',ascending=False).drop_duplicates(['timing','model'])
com=subprocess.run(['git','rev-parse','--short','HEAD'],capture_output=True,text=True).stdout.strip();LB=[];SEL=[]
for r in pick.itertuples():
    g=B[(B.timing==r.timing)&(B.model==r.model)&(B.cand==r.candidate)&(B.ev>=r.ev_threshold)].copy();g['threshold']=r.ev_threshold;g['model_version']=f"{cfg['version']}/{r.model}/{r.timing}";SEL.append(g);res={}
    for pr in('development','check_2025_26','current_2026_27','after_development'):
        z=g[g.period!='development'] if pr=='after_development' else g[g.period==pr];s=c.summary(z.u,z.odds,z.date,z.p/(z.p+z.pl),z.clv.values,REPS);res[pr]=s;LB.append(dict(model=r.model,timing=r.timing,candidate=r.candidate,ev_threshold=r.ev_threshold,period=pr,**s))
    s=res['after_development'];n=s.get('n',0);st='Insufficient data' if n<cfg['targets']['min_n'] else 'Rejected' if s['roi']<=0 or res['development']['roi']<=0 else 'Promising' if s['roi_lo']>0 and s['roi']>=.03 and res['current_2026_27'].get('roi',-1)>0 and res['check_2025_26'].get('roi',-1)>0 else 'Inconclusive'
    for x in LB[-4:]: x['status']=st
LB=pd.DataFrame(LB);LB.to_csv('reports/model_leaderboard.csv',index=False);SEL=pd.concat(SEL);SEL.to_parquet('data/selections.parquet',index=False);json.dump(dict(commit=com),open('data/run.json','w'))
pd.set_option('display.width',220);print(LB[['model','timing','candidate','ev_threshold','period','n','win_pct','break_even_pct','roi','roi_lo','roi_hi','clv_prob_pts','status']].round(3).to_string(index=False))
