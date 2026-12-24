"""Prediction log, calibration, monthly/conference/odds breakdowns, summary, experiment log, registry, model card. Usage: python3 reports_build.py"""
import os,json,sys,numpy as np,pandas as pd,yaml,subprocess,datetime as dt,core as c
cfg=yaml.safe_load(open('config.yaml'));S=pd.read_parquet('data/selections.parquet');S['period']=np.where(S.period=='development','development',S.period);LB=pd.read_csv('reports/model_leaderboard.csv');D=pd.read_parquet('data/table.parquet').set_index('game_id');now=dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%dT%H:%MZ')
j=D.loc[S.game_id];O=pd.DataFrame(dict(game_id=S.game_id.values,information_cutoff=S.date.dt.strftime('%Y-%m-%d').values,created_utc=now,season=S.season.values,away=j.away_location.values,home=j.home_location.values,market=S.market.values,model=S.model.values,timing=S.timing.values,side=S.side.values,line=S.line.values,recorded_odds=S.odds.values,sportsbook=j.book.values,predicted_probability=(S.p/(S.p+S.pl)).round(4).values,market_no_vig_probability=S.mkt_p.round(4).values,fair_odds=c.fair(S.p/(S.p+S.pl)).round(0),expected_value=S.ev.round(4).values,final=(j.pts_a.astype(int).astype(str)+'-'+j.pts_h.astype(int).astype(str)).values,settlement=np.select([S.u>0,S.u<0],['win','loss'],'push'),units=S.u.round(4).values,period=S.period.values,model_version=S.model_version.values))
O.to_csv('reports/backtest_predictions.csv',index=False)
B=pd.read_parquet('data/bets_all.parquet');keep=LB.drop_duplicates(['model','timing'])[['model','timing','candidate']];R=[]
for r in keep.itertuples():
    g=B[(B.model==r.model)&(B.timing==r.timing)&(B.cand==r.candidate)&(B.u!=0)].copy();g['q']=g.p/(g.p+g.pl)
    for per,z0 in(('development',g[g.season<=2025]),('after_development',g[g.season>=2026])):
        for b,z in z0.groupby(pd.cut(z0.q,[0,.35,.4,.45,.475,.5,.525,.55,.575,.6,1]),observed=True):
            if len(z)>=30: R.append(dict(model=r.model,timing=r.timing,candidate=r.candidate,period=per,bucket=str(b),n=len(z),predicted=z.q.mean(),actual=(z.u>0).mean(),market=z.mkt_p.mean()))
R=pd.DataFrame(R).round(4);R.to_csv('reports/calibration_report.csv',index=False)
W=[]
S['month']=S.date.dt.strftime('%Y-%m');S['odds_range']=pd.cut(S.odds,[-151,-125,-110.01,-100,120,201],labels=['-150 to -126','-125 to -111','-110 to -100','+100 to +120','+121 to +200']).astype(str);S['conference_id']=S.conf.astype(str)
for dim in('season','month','odds_range','conference_id'):
    for (m,t,v),z in S.groupby(['model','timing',dim]): W.append(dict(model=m,timing=t,breakdown=dim,value=v,**{k:x for k,x in c.summary(z.u,z.odds,z.date,reps=10).items() if k in('n','wins','losses','pushes','win_pct','net_units','roi')}))
pd.DataFrame(W).round(4).to_csv('reports/breakdowns.csv',index=False)
A=pd.read_csv('reports/all_models_all_thresholds.csv');E=A.assign(kind='model x threshold',experiment=A.model+' '+A.timing+' '+A.candidate+' EV>='+A.ev_threshold.astype(str))[['kind','experiment','period','n','win_pct','roi','roi_lo','roi_hi']]
P=pd.read_csv('reports/market_discovery_report.csv');E2=pd.concat([pd.DataFrame(dict(kind='market pattern',experiment=P.market+': '+P.pattern,period=q,n=P[q+'_n'],win_pct=P[q+'_win_pct'],roi=P[q+'_roi'],roi_lo=P[q+'_roi_lo'],roi_hi=P[q+'_roi_hi'],outcome=P.status)) for q in('discover','confirm','current')])
Z=pd.read_csv('reports/robustness.csv');E3=pd.DataFrame(dict(kind='robustness',experiment=Z.rule+': '+Z.test,period='after development',n=Z.n,win_pct=Z.win,roi=Z.roi));pd.concat([E,E2,E3]).round(4).to_csv('reports/experiment_log.csv',index=False)
base=B[B.cand=='A_market'];S2=S[(S.season>=2026)];opn=S2[S2.timing=='open'];pro=opn[opn.model.isin(['EDGE-S2','EDGE-T2'])]
def dd(z): z=z.sort_values('date');return {k:(round(v,4) if isinstance(v,float) else v) for k,v in c.summary(z.u,z.odds,z.date,z.p/(z.p+z.pl),z.clv.values,2000).items()}
J=dict(generated_utc=now,version=cfg['version'],games=int(len(D)),games_with_close_spread=int(D.sp_c.notna().sum()),games_with_open_spread=int(D.sp_o.notna().sum()),market_baseline_roi={k:round(float(v),4) for k,v in base.groupby('timing').u.mean().items()},models=json.loads(LB.to_json(orient='records')),promising_pair_after_development=dd(pro),promising_pair_this_season=dd(pro[pro.season==2027]),all_open_models_this_season=dd(opn[opn.season==2027]),all_open_models_after_development=dd(opn),experiments_logged=int(len(E)+len(E2)+len(E3)))
json.dump(J,open('reports/backtest_summary.json','w'),indent=1)
from models import candidates as C
fs=json.load(open('data/feature_sets.json'))
for r in LB[LB.period=='after_development'].itertuples():
    json.dump(dict(version=f"{cfg['version']}/{r.model}/{r.timing}",code_commit=json.load(open('data/run.json'))['commit'],training='all games since 2020-11 that precede the season being predicted',development=cfg['timing'][r.timing]['dev'],after_development=[2026,2027],candidate=r.candidate,ev_threshold=r.ev_threshold,odds_range=cfg['odds_range'],hyperparameters=C.PARAMS,features=fs['total' if '-T' in r.model else 'margin'],calibration='shift added to the no-vig market probability on the normal scale',sources=['SportsDataverse box scores, schedules, play-by-play','ESPN public odds endpoint'],status=r.status,results=json.loads(LB[(LB.model==r.model)&(LB.timing==r.timing)].to_json(orient='records'))),open(f'registry/{r.model}-{r.timing}-v1.0.0.json','w'),indent=1)
print(json.dumps({k:J[k] for k in('games','games_with_close_spread','games_with_open_spread','market_baseline_roi','promising_pair_after_development','promising_pair_this_season','all_open_models_this_season','all_open_models_after_development','experiments_logged')},indent=1));print(R[(R.timing=='open')&R.model.isin(['EDGE-S2','EDGE-T2'])&(R.period=='after_development')].to_string())
