"""Raw provider rows -> one clean row per game: a primary book at open and close, plus the cross-book median.
Usage: python3 process/odds.py <raw.jsonl.gz> <games.parquet> <out.parquet> <coverage.csv>"""
import sys,gzip,json,numpy as np,pandas as pd
raw,gp,out,cov=sys.argv[1:5]
SKIP=('live','accuscore','numberfire','teamrankings','betegy')       # in-game feeds and prediction sites are not pregame books
PRI=['draftkings','draft kings','espn bet','consensus','caesars sportsbook','caesars sportsbook (new jersey)','caesars sportsbook (colorado)','unibet','mgm','westgate','sugarhouse','pointsbet']
def n(x):
    s=str(x if x is not None else '').upper().replace('+','')
    if s in('EVEN','PK'): return 100. if s=='EVEN' else 0.
    try: return float(s)
    except ValueError: return np.nan
def dig(o,*k):
    for i in k: o=o.get(i) if isinstance(o,dict) else None
    return o
def price(x): x=n(x);return x if abs(x)>=100 else np.nan
def spr(x): s=str(x or '').upper();return 0. if s in('EVEN','PK') else n(x)
def grab(i,w):
    h,a=i.get('homeTeamOdds') or {},i.get('awayTeamOdds') or {}
    r=dict(sp=spr(dig(h,w,'pointSpread','american')),ph=price(dig(h,w,'spread','american')),pa=price(dig(a,w,'spread','american')),mh=price(dig(h,w,'moneyLine','american')),ma=price(dig(a,w,'moneyLine','american')),tot=n(dig(i,w,'total','american')),po=price(dig(i,w,'over','american')),pu=price(dig(i,w,'under','american')))
    if w=='close':
        z=dict(sp=n(i.get('spread')),ph=price(h.get('spreadOdds')),pa=price(a.get('spreadOdds')),mh=price(h.get('moneyLine')),ma=price(a.get('moneyLine')),tot=n(i.get('overUnder')),po=price(i.get('overOdds')),pu=price(i.get('underOdds')))
        r={k:(r[k] if r[k]==r[k] else z[k]) for k in r}
    return r
R=[];seen=set();dup=0
for l in gzip.open(raw,'rt'):
    d=json.loads(l)
    if d['game_id'] in seen: dup+=1;continue
    seen.add(d['game_id']);B=[(i['provider']['name'].lower().strip(),i) for i in d['items'] if i.get('provider',{}).get('name')]
    B=[(b,i) for b,i in B if not any(s in b for s in SKIP)];r=dict(game_id=d['game_id'],books=len(B))
    if B:
        C=[(b,grab(i,'close'),i) for b,i in B];full=lambda x:sum(x[k]==x[k] for k in x)
        b,c,i=sorted(C,key=lambda t:(-(t[1]['sp']==t[1]['sp'])-(t[1]['tot']==t[1]['tot']),PRI.index(t[0]) if t[0] in PRI else 99,-full(t[1])))[0]
        r['book']=b;r.update({k+'_c':v for k,v in c.items()});r.update({k+'_o':v for k,v in grab(i,'open').items()})
        for k in('sp','tot'): v=[x[1][k] for x in C if x[1][k]==x[1][k]];r[k+'_med']=np.median(v) if v else np.nan;r[k+'_rng']=max(v)-min(v) if v else np.nan
    R.append(r)
O=pd.DataFrame(R);G=pd.read_parquet(gp);G=G[G.played.astype(bool)][['game_id','season','date','pts_h','pts_a']];M=G.merge(O,on='game_id',how='left');bad={}
dec=lambda a:np.where(a>0,1+a/100,1+100/np.abs(a))
def blank(mask,cols,name): mask=pd.Series(mask,index=M.index).fillna(False).astype(bool);bad[name]=int(mask.sum());M.loc[mask,cols]=np.nan
for w in'co':
    blank(M['tot_'+w].notna()&~M['tot_'+w].between(95,215),['tot_'+w,'po_'+w,'pu_'+w],'impossible total '+w)
    blank(M['sp_'+w].abs()>65,['sp_'+w,'ph_'+w,'pa_'+w],'impossible spread '+w)
    for a,b,c in(('ph','pa','spread'),('po','pu','total'),('mh','ma','moneyline')):
        v=1/dec(M[f'{a}_{w}'])+1/dec(M[f'{b}_{w}']);M[f'hold_{c[0]}_{w}']=v-1
        blank((v<.99)|(v>(1.15 if c!='moneyline' else 1.25)),[f'{a}_{w}',f'{b}_{w}'],f'impossible {c} price pair {w}')
    blank((M['sp_'+w].abs()>=3)&(np.sign(M['sp_'+w])!=np.sign(M['mh_'+w]-M['ma_'+w]))&M['mh_'+w].notna()&M['ma_'+w].notna(),[k+'_'+w for k in('sp','ph','pa','mh','ma')],'spread and moneyline disagree '+w)
M['m']=M.pts_h-M.pts_a;M['t']=M.pts_h+M.pts_a;M['open_flip']=(M.sp_o*M.sp_c<0)&((M.sp_o-M.sp_c).abs()>6);blank(M.open_flip,[k+'_o' for k in('sp','ph','pa','mh','ma')],'open spread sign error');M=M.drop(columns='open_flip')
M.to_parquet(out)
pct=lambda s:round(100*s.notna().mean(),1)
C=M.groupby('season').apply(lambda x:pd.Series(dict(games=len(x),any_book=round(100*(x.books>0).mean(),1),close_spread=pct(x.sp_c),close_spread_prices=pct(x.ph_c+x.pa_c),close_total=pct(x.tot_c),close_total_prices=pct(x.po_c+x.pu_c),close_moneylines=pct(x.mh_c+x.ma_c),open_spread=pct(x.sp_o),open_total=pct(x.tot_o),open_moneylines=pct(x.mh_o+x.ma_o),avg_books=round(x.books.mean(),1),main_book=x.book.mode().iloc[0],spread_mae=round((x.m+x.sp_c).abs().mean(),2),open_spread_mae=round((x.m+x.sp_o).abs().mean(),2),total_mae=round((x.t-x.tot_c).abs().mean(),2),over_rate=round((x.t>x.tot_c)[x.tot_c.notna()&(x.t!=x.tot_c)].mean(),3),home_cover=round(((x.m+x.sp_c)>0)[x.sp_c.notna()&(x.m+x.sp_c!=0)].mean(),3))),include_groups=False).reset_index()
C.to_csv(cov,index=False);print(C.T.to_string());print('duplicates',dup);print(bad)
