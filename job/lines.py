"""Capture DraftKings lines (via ESPN) and the ESPN injury feed for games that have not tipped, log each pick once,
keep the last pre-tip line as the close, then rebuild the page.
Usage: python3 job/lines.py [finals.json]"""
import sys,os,json,csv,time,urllib.request,datetime as dt
CORE=os.environ.get('ESPN_CORE','https://sports.core.api.espn.com');SITE=os.environ.get('ESPN_SITE','https://site.api.espn.com')
now=dt.datetime.fromisoformat(os.environ['NOW']) if 'NOW' in os.environ else dt.datetime.now(dt.timezone.utc)
stamp=now.strftime('%Y-%m-%dT%H:%M:00Z');T=lambda s:dt.datetime.fromisoformat(s.replace('Z','+00:00'))
def get(u):
    for i in range(3):
        try: return json.load(urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'Mozilla/5.0'}),timeout=20))
        except Exception as e: err=e;time.sleep(1+i if 'NOW' not in os.environ else 0)
    raise err
def num(x):
    x=str(x if x is not None else '').upper().replace('+','')
    if x in('PK','EVEN','PICK'): return 0.
    try: return float(x)
    except ValueError: return None
sys.path.insert(0,'edge60/live');import log as edge60
def dig(o,*k):
    for i in k: o=o.get(i) if isinstance(o,dict) else None
    return o
S=json.load(open('data/slate.json'));EP='data/edge60_log.json';elog=json.load(open(EP)) if os.path.exists(EP) else [];shifts=json.load(open('data/edge60_shifts.json')) if os.path.exists('data/edge60_shifts.json') else {};epicks=0;LP='data/picks_log.json';log=json.load(open(LP));by={e['id']:e for e in log}
live=json.load(open('data/lines.json')) if os.path.exists('data/lines.json') else {}
snap=f"data/snapshots/{now:%Y-%m}.csv";new=not os.path.exists(snap);ok=fail=none=logged=0
with open(snap,'a',newline='') as fh:
    w=csv.writer(fh)
    if new: w.writerow(['captured_utc','game_id','away','home','home_spread','total','home_ml','away_ml','book'])
    for g in S['games']:
        if T(g['tip'])<=now or T(g['tip'])-now>dt.timedelta(hours=36): continue
        i=g['id']
        try: j=get(f"{CORE}/v2/sports/basketball/leagues/mens-college-basketball/events/{i}/competitions/{i}/odds")
        except Exception as e: fail+=1;print('no answer',i,repr(e)[:90]);continue
        it=next((x for x in j.get('items',[]) if dig(x,'homeTeamOdds') and 'live' not in (dig(x,'provider','name') or '').lower()),None)
        sp=num(dig(it,'homeTeamOdds','current','pointSpread','american')) if it else None
        if sp is None: none+=1;continue
        ok+=1;L=dict(sp=sp,tot=num(it.get('overUnder')),hml=num(dig(it,'homeTeamOdds','moneyLine')),aml=num(dig(it,'awayTeamOdds','moneyLine')),book=dig(it,'provider','name') or '',at=stamp,ph=num(dig(it,'homeTeamOdds','current','spread','american') or dig(it,'homeTeamOdds','spreadOdds')),pa=num(dig(it,'awayTeamOdds','current','spread','american') or dig(it,'awayTeamOdds','spreadOdds')),po=num(it.get('overOdds')),pu=num(it.get('underOdds')),open_sp=num(dig(it,'homeTeamOdds','open','pointSpread','american')),open_tot=num(dig(it,'open','total','american')))
        for q in('ph','pa','po','pu'): L[q]=100. if L[q]==0 else L[q]
        epicks+=edge60.run(g,L,stamp,elog,shifts)
        live[str(i)]=L;w.writerow([stamp,i,g['away'],g['home'],sp,L['tot'],L['hml'],L['aml'],L['book']])
        e=by.get(i)
        # a pick is logged once, on game day's slate, and its line and side never change afterwards
        if e is None and T(g['tip'])-now<=dt.timedelta(hours=16):
            edge=round(g['m']+sp,1);e=dict(id=i,date=g['date'],home=g['home'],away=g['away'],model='v3',model_margin=g['m'],line=sp,edge=edge,pick='home' if edge>0 else 'away',model_total=g['t'],line_total=L['tot'],logged_utc=stamp,tip=g['tip'],close=sp,result=None);log.append(e);by[i]=e;logged+=1
        elif e is not None and e.get('model')=='v3': e['close']=sp
        if 'NOW' not in os.environ: time.sleep(.15)
if len(sys.argv)>1:
    fin=json.load(open(sys.argv[1]))
    edge60.grade(elog,fin)
    for e in log:
        if e['result'] is None and str(e['id']) in fin:
            h,a=fin[str(e['id'])];c=h-a+e['line'];e['final']=f'{a}-{h}';e['result']='push' if c==0 else 'win' if (c>0)==(e['pick']=='home') else 'loss'
inj=None
try:
    j=get(f"{SITE}/apis/site/v2/sports/basketball/mens-college-basketball/injuries").get('injuries') or [];inj=len(j)
    if j: json.dump(j,open(f'data/snapshots/injuries-{now:%Y-%m-%dT%H}.json','w'))
except Exception as e: print('injury feed failed',repr(e)[:90])
keep={str(g['id']) for g in S['games']};live={k:v for k,v in live.items() if k in keep}
json.dump(live,open('data/lines.json','w'),indent=1);json.dump(log,open(LP,'w'),indent=1);json.dump(elog,open(EP,'w'),indent=1)
json.dump(dict(at=stamp,lines=ok,no_line=none,failed=fail,injury_teams=inj),open('data/status.json','w'))
print(f'lines {ok}, no line yet {none}, failed {fail}, new picks {logged}, EDGE60 picks {epicks}, injury teams {inj}')
import subprocess;subprocess.run([sys.executable,'job/board.py'],check=True)
if fail and not ok: sys.exit('ESPN did not answer for any game')
