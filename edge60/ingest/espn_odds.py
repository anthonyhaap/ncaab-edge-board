"""Collect sportsbook odds for finished games from ESPN's public odds endpoint.
Usage: python3 espn_odds.py <game_ids.csv> <out.jsonl.gz> <seasons comma list> [sample size per season]
Raw provider rows are stored unmodified apart from dropping link fields. Resumable: ids already in the output are skipped."""
import sys,json,gzip,csv,os,time,random,urllib.request,urllib.error,concurrent.futures as cf,datetime as dt
ids,out,seasons=sys.argv[1:4];N=int(sys.argv[4]) if len(sys.argv)>4 else 0
U='https://sports.core.api.espn.com/v2/sports/basketball/leagues/mens-college-basketball/events/{0}/competitions/{0}/odds?limit=50'
def strip(o):
    if isinstance(o,dict): return {k:strip(v) for k,v in o.items() if k not in('$ref','links','link','team','propBets','fraction','displayValue','alternateDisplayValue')}
    return [strip(x) for x in o] if isinstance(o,list) else o
def one(r):
    for k in range(4):
        try:
            j=json.load(urllib.request.urlopen(urllib.request.Request(U.format(r['game_id']),headers={'User-Agent':'Mozilla/5.0'}),timeout=25))
            return dict(game_id=int(r['game_id']),season=int(r['season']),items=strip(j.get('items',[])))
        except urllib.error.HTTPError as e:
            if e.code==404: return dict(game_id=int(r['game_id']),season=int(r['season']),items=[],err=404)
            err=e.code
        except Exception as e: err=repr(e)[:60]
        time.sleep(2**k)
    return dict(game_id=int(r['game_id']),season=int(r['season']),items=None,err=str(err))
R=[r for r in csv.DictReader(open(ids)) if r['season'] in seasons.split(',')]
if N: random.seed(60);R=[x for s in seasons.split(',') for x in random.sample([r for r in R if r['season']==s],N)]
done=set()
if os.path.exists(out): done={json.loads(l)['game_id'] for l in gzip.open(out,'rt')}
R=[r for r in R if int(r['game_id']) not in done];t=time.time();n=bad=0;S={}
with gzip.open(out,'at') as f, cf.ThreadPoolExecutor(6) as ex:
    for d in ex.map(one,R):
        n+=1
        if d['items'] is None: bad+=1;continue
        f.write(json.dumps(d,separators=(',',':'))+'\n')
        s=S.setdefault(d['season'],dict(n=0,any=0,books={},spread=0,total=0,ml=0,open=0,close=0,sp_price=0));s['n']+=1;I=d['items']
        if I:
            s['any']+=1
            for i in I: b=(i.get('provider') or {}).get('name');s['books'][b]=s['books'].get(b,0)+1
            h=lambda *k:any(all(c is not None for c in [__import__('functools').reduce(lambda o,x:o.get(x) if isinstance(o,dict) else None,k,i)]) for i in I)
            s['spread']+=h('spread');s['total']+=h('overUnder');s['ml']+=h('homeTeamOdds','moneyLine') and h('awayTeamOdds','moneyLine');s['open']+=h('homeTeamOdds','open','pointSpread');s['close']+=h('homeTeamOdds','close','pointSpread');s['sp_price']+=h('homeTeamOdds','spreadOdds')
print(dt.datetime.now(dt.timezone.utc).isoformat(),'fetched',n,'failed',bad,round(time.time()-t),'s')
for s,v in sorted(S.items()): print(s,json.dumps(v))
