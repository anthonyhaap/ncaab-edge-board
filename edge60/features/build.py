"""Pregame feature table = walk-forward ratings and blocks + rolling 3/5/10-game form, consistency, venue splits, joined to odds.
Usage: python3 features/build.py <features_v3.parquet> <odds.parquet> <games.parquet> <out.parquet>"""
import sys,os;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import numpy as np,pandas as pd,blocks
fv,od,gm,out=sys.argv[1:5];UP='--upcoming' in sys.argv;F=pd.read_parquet(fv);F=F[F.played.astype(bool)|UP].reset_index(drop=True);O=pd.read_parquet(od).drop(columns=['season','date','pts_h','pts_a','m','t'])
X,T,G=blocks.build(F);X=X.add_prefix('m_');T=T.add_prefix('t_')
g=pd.read_parquet(gm)[['game_id','home_id','away_id','home_conference_id','away_conference_id','status_period']];K=F[['game_id','season','date','tip','played','home_location','away_location','neutral','conference_competition','margin','total','pts_h','pts_a','pace','h_eff','a_eff']].merge(g,on='game_id')
K['base_m']=X.m_base;K['base_t']=T.t_t
# rolling results relative to expectation (opponent, venue and pace already in the expectation); each value uses earlier DAYS only
e=K.margin-K.base_m;et=K.total-K.base_t
L=pd.concat([pd.DataFrame(dict(game_id=K.game_id,season=K.season,date=K.date,t=K[s+'_id'],side=s[0],e=e*sg,et=et,ven=np.where(K.neutral,'n',s[0]))) for s,sg in(('home',1),('away',-1))]).sort_values(['t','season','date','game_id'])
q=L.groupby(['t','season'])
for n in(3,5,10):
    k=n/(n+8.)   # regression toward zero for small windows
    L[f'r{n}']=q.e.transform(lambda s:s.shift(1).rolling(n,min_periods=1).mean()).fillna(0)*k;L[f'rt{n}']=q.et.transform(lambda s:s.shift(1).rolling(n,min_periods=1).mean()).fillna(0)*k
L['sd']=q.e.transform(lambda s:s.shift(1).rolling(12,min_periods=4).std()).fillna(11);v=L.groupby(['t','season','ven']);c=v.cumcount();L['ven_e']=v.e.transform(lambda s:s.shift(1).expanding().mean()).fillna(0)*c/(c+8)
for s in'ha':
    z=L[L.side==s].set_index('game_id').loc[K.game_id]
    for c in('r3','r5','r10','rt3','rt5','rt10','sd','ven_e'): K[f'{c}_{s}']=z[c].values
for n in(3,5,10): X[f'm_r{n}_d']=K[f'r{n}_h']-K[f'r{n}_a'];T[f't_rt{n}']=K[f'rt{n}_h']+K[f'rt{n}_a']
X['m_sd_sum']=K.sd_h+K.sd_a;X['m_ven_d']=K.ven_e_h-K.ven_e_a;T['t_sd']=X.m_sd_sum
sit=['m_'+c for c in G['conditions']+G['absences']+['depth_de','new_de','fr_de']];mat=['m_'+c for c in G['matchup']+G['isolation']+G['teamstats']]
R=pd.concat([K,X,T],axis=1).merge(O,on='game_id',how='left');R.to_parquet(out);import json
json.dump(dict(margin=list(X),total=list(T),situational=sit,matchup=mat),open(os.path.join(os.path.dirname(out),'feature_sets.json'),'w'));print(R.shape,R.groupby('season').size().to_dict(),'NaN in features',int(R[list(X)+list(T)].isna().sum().sum()))
