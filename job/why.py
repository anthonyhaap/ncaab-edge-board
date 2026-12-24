"""Split each team's gap from the model into points by cause, and find lineup changes. Import: parts(features, games)"""
import numpy as np,pandas as pd
CAUSES=['o3','o2','oto','oreb','oft','d3','d2','dto','dreb','dft']
def parts(F,G,seasons):
    """one row per team-game: actual minus expected, in points, positive = good for the team"""
    c=['game_id','home_id','away_id']+[f'{k}_{s}' for k in('fga','fgm','tpa','tpm','fta','ftm','orb','drb','tov','pts') for s in'ha'];X=F[F.season.isin(seasons)&F.played.astype(bool)].merge(G[c],on='game_id',suffixes=('','_g'));R=[]
    pos=(X.fga_h-X.orb_h+X.tov_h+.475*X.fta_h+X.fga_a-X.orb_a+X.tov_a+.475*X.fta_a)/2
    def off(s,o):
        e=lambda k:X[f'{s}_{k}']/100;ta,a=X[f'tpa_{s}'],X[f'fga_{s}'];two=a-ta;x3=e('tpp');x2=((e('efg')-1.5*e('tpar')*x3)/(1-e('tpar'))).clip(.3,.7);miss=X[f'orb_{s}']+X[f'drb_{o}']
        return dict(three=3*(X[f'tpm_{s}']-ta*x3),two=2*((X[f'fgm_{s}']-X[f'tpm_{s}'])-two*x2),to=(e('tov')*pos-X[f'tov_{s}'])*1.05,reb=(X[f'orb_{s}']-e('orb')*miss)*1.05,ft=X[f'ftm_{s}']-e('ftr')*a*.72)
    H,A=off('h','a'),off('a','h')
    for me,op,t,sg in((H,A,'home_id',1),(A,H,'away_id',-1)):
        R.append(pd.DataFrame(dict(game_id=X.game_id,season=X.season,date=X.date,t=X[t],**{k:me[v] for k,v in zip(CAUSES[:5],('three','two','to','reb','ft'))},**{k:-op[v] for k,v in zip(CAUSES[5:],('three','two','to','reb','ft'))})))
    return pd.concat(R).sort_values(['t','season','date'])
GOOD=dict(o3='Hot from three',o2='Finishing twos well',oto='Taking care of the ball',oreb='Winning the offensive glass',oft='Getting more from the free-throw line',d3='Opponents cold from three',d2='Opponents missing twos',dto='Forcing extra turnovers',dreb='Keeping opponents off the glass',dft='Opponents getting less at the line')
BAD=dict(o3='Cold from three',o2='Missing twos',oto='Too many turnovers',oreb='Few second chances',oft='Little from the free-throw line',d3='Opponents hot from three',d2='Opponents finishing twos',dto='Not forcing turnovers',dreb='Giving up second chances',dft='Opponents living at the line')
def reasons(F,G,P,gaps,season=2027):
    """{team: {'why':[...],'line':[...]}}; gaps = DataFrame(game_id,t,gap)"""
    A=parts(F,G,[season]);M=A.groupby('t')[CAUSES].mean();M=M-M.mean()                 # against the league average so a shared bias cancels
    X=F[(F.season==season)&F.played.astype(bool)].merge(G[['game_id','home_id','away_id','tpa_h','tpm_h','tpa_a','tpm_a']],on='game_id');Z=[]
    for me,op,s,o in(('home_id',0,'h','a'),('away_id',0,'a','h')): Z.append(pd.DataFrame(dict(t=X[me],m=X[f'tpm_{s}'],a=X[f'tpa_{s}'],x=X[f'{s}_tpp']/100*X[f'tpa_{s}'],om=X[f'tpm_{o}'],oa=X[f'tpa_{o}'],ox=X[f'{o}_tpp']/100*X[f'tpa_{o}'])))
    Z=pd.concat(Z).groupby('t').sum();gm=gaps.set_index(['game_id','t']).gap;avg=gaps.groupby('t').gap.mean();out={}
    cur=P[(P.season==season)];old=P[P.season<season].sort_values('date').groupby('pid').agg(team=('team','last'),s=('season','last'));names={}
    for a in('home','away'): names.update(dict(zip(G[a+'_id'],G[a+'_location'])))
    for t,m in M.iterrows():
        d=avg.get(t,0);sg=1 if d>=0 else -1;k=(m*sg).sort_values(ascending=False);W=[]
        for c,v in k.items():
            if v<1 or len(W)==2: break
            x=(GOOD if sg>0 else BAD)[c];z=Z.loc[t]
            if c=='o3' and z.a: x+=f" ({100*z.m/z.a:.0f}% vs {100*z.x/z.a:.0f}% expected)"
            if c=='d3' and z.oa: x+=f" ({100*z.om/z.oa:.0f}% vs {100*z.ox/z.oa:.0f}% expected)"
            W.append([x,round(float(v*sg),1)])
        q=cur[cur.team==t];g=q.drop_duplicates('game_id').sort_values('date').game_id.tolist();L=[]
        if g:
            s=q.groupby('pid').agg(nm=('name','last'),pts=('pts','sum'),mn=('min','sum'),gp=('game_id','nunique'));s['ppg']=s.pts/s.gp;s=s[(s.gp>=.3*len(g))&(s.mn/s.gp>=18)].sort_values('ppg',ascending=False)
            for pid,r in s.head(3).iterrows():
                if r.ppg<12: continue
                if pid not in old.index: L.append(f"{r.nm} ({r.ppg:.0f} ppg) is new to Division I")
                elif old.team[pid]!=t: L.append(f"{r.nm} ({r.ppg:.0f} ppg) came from {names.get(old.team[pid],'another school')}")
            best=None
            for pid,r in s.head(6).iterrows():
                on=set(q[q.pid==pid].game_id);w=[gm[(i,t)] for i in g if i in on and (i,t) in gm.index];wo=[gm[(i,t)] for i in g if i not in on and (i,t) in gm.index]
                if len(w)>=3 and len(wo)>=3 and abs(np.mean(w)-np.mean(wo))>=5 and (best is None or abs(np.mean(w)-np.mean(wo))>best[0]): best=(abs(np.mean(w)-np.mean(wo)),f"With {r.nm}: {np.mean(w):+.1f} in {len(w)} games. Without: {np.mean(wo):+.1f} in {len(wo)}")
            if best: L.insert(0,best[1])
        out[int(t)]=dict(why=W,line=L[:3])
    return out
