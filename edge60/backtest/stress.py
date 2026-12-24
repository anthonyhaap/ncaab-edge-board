import sys,os;sys.path.insert(0,os.getcwd())
import numpy as np,pandas as pd,core as c
S=pd.read_parquet('data/selections.parquet');D=pd.read_parquet('data/table.parquet').set_index('game_id');S=S.join(D[['sp_c','sp_o','tot_c','tot_o','sp_med','tot_med','book','m_early' if 'm_early' in D else 'pace','tip','home_location','away_location','margin','total','base_m','base_t','books']],on='game_id')
r=lambda z:f'{len(z):5d} {(z.u>0).sum()/max((z.u!=0).sum(),1):.3f} ROI {z.u.mean():+.3f}'
for (m,t),g in S.groupby(['model','timing']):
    if m in('EDGE-M1','EDGE-M2'): continue
    mv=(g.sp_o-g.sp_c).abs() if m[5]=='S' else (g.tot_o-g.tot_c).abs();off=(g.sp_c-g.sp_med).abs() if m[5]=='S' else (g.tot_c-g.tot_med).abs()
    print(f'\n{m} {t}  all {r(g)}')
    if t=='open':
        for a,b in((0,0),(.5,1.5),(2,3),(3.5,5),(5.5,99)): print('   line later moved',a,b,r(g[mv.between(a,b)]))
    else: print('   vs other books within 0.5',r(g[off<=.5]),'| further',r(g[off>.5]))
    print('   by season',{int(s):r(z) for s,z in g.groupby('season')});print('   by month',{int(s):r(z) for s,z in g.groupby(g.date.dt.month)});print('   by book',{s:r(z) for s,z in g.groupby('book')})
    print('   price',{str(k):r(z) for k,z in g.groupby(pd.cut(g.odds,[-151,-125,-115,-109,-100,99,125,201]),observed=True)})
g=S[(S.model=='EDGE-S1')&(S.timing=='open')].copy();g['mv']=(g.sp_o-g.sp_c).abs();print(g.sort_values('mv',ascending=False)[['date','away_location','home_location','sp_o','sp_c','side','odds','p','margin','base_m','u']].head(14).to_string(index=False))
# naive check: does the opener itself have bias?
T=D.reset_index();T=T[T.sp_o.notna()];print('opener naive: home',((T.margin+T.sp_o)>0).mean(),'fav cover',(np.where(T.sp_o<0,T.margin+T.sp_o,-(T.margin+T.sp_o))>0).mean(),'| open<->close mean abs move',(T.sp_o-T.sp_c).abs().groupby(T.season).mean().to_dict(),'share>5',((T.sp_o-T.sp_c).abs()>5).groupby(T.season).mean().round(3).to_dict())
print('season-year model vs closing by simple gap bet: over all games, B shrunk')
