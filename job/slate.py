"""Write data/slate.json: season record + upcoming games. Usage: python3 job/slate.py <work_dir> <dates...>"""
import sys,json,pandas as pd
W=sys.argv[1];ds=sys.argv[2:];F=pd.read_parquet(f'{W}/pred.parquet');P=pd.read_parquet(f'{W}/players.parquet');GG=pd.read_parquet(f'{W}/games.parquet').set_index('game_id')
pl=F.played.astype(bool);cur=F[pl];L=cur[cur.line.notna()];e=L.m3+L.line;c=L.margin+L.line;w=(c!=0)&((e>0)==(c>0))
season=dict(games=len(L),model_mae=round(float((L.m3-L.margin).abs().mean()),2),line_mae=round(float(c.abs().mean()),2),fav_pct=float(((L.line<0)==(L.margin>0)).mean()),model_pct=float(((L.m3>0)==(L.margin>0)).mean()),
  rows=[[t,int(((e.abs()>=t)&(c!=0)).sum()),int(w[e.abs()>=t].sum())] for t in range(5)],months=[[m,int((x!=0).sum()),int(w[x.index].sum())] for m,x in c.groupby(L.date.dt.strftime('%Y-%m'))])
Q=P[P.season==2027].sort_values('date')
def star(t):
    q=Q[Q.team==t];n=q.game_id.nunique()
    if not n: return None
    s=q.groupby('pid').agg(p=('pts','sum'),mn=('min','sum'),g=('game_id','nunique'),nm=('name','last'),lg=('date','max'));k=s[s.g>=max(3,.3*n)].sort_values('p',ascending=False)
    if not len(k): return None
    r=k.iloc[0];o=s[(s.mn/s.g>=18)&(s.g>=.4*n)&(s.lg<q.date.max())];return dict(n=r.nm,ppg=r.p/r.g,out=list(o.nm))
g=[];have=set(F[~pl].date.dt.strftime('%Y-%m-%d'));ds=[d for d in ds if d in have][:2]   # next two days with games
for r in F[~pl&F.date.dt.strftime('%Y-%m-%d').isin(ds)].sort_values('tip').itertuples():
    z=GG.loc[r.game_id];k=[]
    for nm,t in((r.away_location,z.away_id),(r.home_location,z.home_id)):
        s=star(t)
        if s: k.append(f"{nm}: {s['n']} {s['ppg']:.0f} ppg"+(f", {' and '.join(s['out'][:2])} missed last game" if s['out'] else ''))
    if max(r.mi_a,r.mi_h)>=600: k.append(f"{r.away_location if r.mi_a>=r.mi_h else r.home_location} travels {max(r.mi_a,r.mi_h):,.0f} miles")
    if abs(r.rest_h-r.rest_a)>=3: k.append(f"{r.home_location if r.rest_h>r.rest_a else r.away_location} has {abs(int(r.rest_h-r.rest_a))} more rest days")
    if r.climb_a>=2.5: k.append(f"altitude {r.alt:,.0f} ft")
    g.append(dict(id=int(r.game_id),date=str(r.date.date()),tip=r.tip.strftime('%Y-%m-%dT%H:%M:00Z'),home=r.home_location,away=r.away_location,home_id=int(z.home_id),away_id=int(z.away_id),neutral=bool(r.neutral),m=round(float(r.m3),1),t=round(float(r.t3),1),p=round(float(r.p3),3),gp=int(min(r.gp_h,r.gp_a)),why=k))
ok=(cur.m3>0)==(cur.margin>0);cp=cur.p3.where(cur.p3>=.5,1-cur.p3);last=cur[cur.date==cur.date.max()].sort_values('tip')
win=dict(n=len(cur),right=int(ok.sum()),conf=[[lab,int(k.sum()),int(ok[k].sum())] for lab,lo,hi in(('90% or more',.9,1.01),('80 to 89%',.8,.9),('70 to 79%',.7,.8),('60 to 69%',.6,.7),('Close to a coin flip',.5,.6)) for k in [(cp>=lo)&(cp<hi)]],last_date=str(cur.date.max().date()),
  last=[[r.away_location,int(r.pts_a),r.home_location,int(r.pts_h),r.home_location if r.m3>0 else r.away_location,round(float(max(r.p3,1-r.p3)),3),bool((r.m3>0)==(r.margin>0))] for r in last.itertuples()])
json.dump(dict(winners=win,data_through=str(cur.date.max().date()),season=season,games=g),open('data/slate.json','w'),indent=1)
fin={int(r.game_id):[int(r.pts_h),int(r.pts_a)] for r in cur.itertuples()};json.dump(fin,open(f'{W}/finals.json','w'));print('slate',len(g),'games; results through',cur.date.max().date())
