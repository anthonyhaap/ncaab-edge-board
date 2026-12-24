"""Hourly step (standard library only): price the locked rules at the numbers on offer right now and log each pick once, before tipoff.
Usage: from job/lines.py -> log.run(game, line, now_iso, log)"""
import math,json,os
from statistics import NormalDist
Z=NormalDist();R=json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'locked_rules.json')))
dec=lambda a:1+a/100 if a>0 else 1+100/abs(a)
def interp(x,xs,ys):
    p=sorted(set(zip(xs,ys)))
    if x<=p[0][0]: return p[0][1]
    for (a,b),(c,d) in zip(p,p[1:]):
        if x<=c: return b+(d-b)*(x-a)/(c-a) if c!=a else d
    return p[-1][1]
def price(rule,L,sh):
    """best eligible side for one rule -> dict or None"""
    k='total' if rule['market']=='total' else 'margin';e=sh.get(k)
    if not e: return None
    if rule['market']=='spread': n,o1,o2,num=L.get('sp'),L.get('ph'),L.get('pa'),None if L.get('sp') is None else -L['sp']
    elif rule['market']=='total': n,o1,o2,num=L.get('tot'),L.get('po'),L.get('pu'),L.get('tot')
    else: n,o1,o2,num=0.,L.get('hml'),L.get('aml'),None if L.get('sp') is None else -L['sp']
    if None in(n,o1,o2,num) or min(abs(o1),abs(o2))<100: return None
    q=1/dec(o1);q=q/(q+1/dec(o2));s=interp(num,e['num'],e['shift'][rule['candidate']]);p=Z.cdf(Z.inv_cdf(min(max(q,1e-4),1-1e-4))+s/e['sd']);best=None
    whole=abs(num%1)<1e-9 and rule['market']!='moneyline';push=(Z.cdf(.5/e['sd'])-Z.cdf(-.5/e['sd'])) if whole else 0.
    for side,o,pp,mq,ln in((('over' if k=='total' else 'home'),o1,p,q,n),(('under' if k=='total' else 'away'),o2,1-p,1-q,n if k=='total' else -n)):
        m=rule['model'];ok={'EDGE-S1':ln<0,'EDGE-S2':ln>=0,'EDGE-T1':side=='over','EDGE-T2':side=='under','EDGE-M1':mq>=.5,'EDGE-M2':mq<.5}[m]
        if not ok or not(R['odds_range'][0]<=o<=R['odds_range'][1]): continue
        ev=(pp*(dec(o)-1)-(1-pp))*(1-push)
        if ev>=rule['ev_threshold'] and (best is None or ev>best['ev']): best=dict(side=side,line=ln,odds=o,p=round(pp,4),market_p=round(mq,4),ev=round(ev,4))
    return best
def run(g,L,at,log,shifts):
    n=0;sh=shifts.get(str(g['id']));have={(e['id'],e['model']):e for e in log}
    for r in R['rules']:
        e=have.get((g['id'],r['model']))
        if e: 
            if r['market']=='spread' and L.get('sp') is not None: e['close']=L['sp'] if e['side']=='home' else -L['sp']
            elif r['market']=='total' and L.get('tot') is not None: e['close']=L['tot']
            elif r['market']=='moneyline': e['close']=L.get('hml') if e['side']=='home' else L.get('aml')
            continue
        b=price(r,L,sh) if sh else None
        if b: log.append(dict(id=g['id'],date=g['date'],tip=g['tip'],home=g['home'],away=g['away'],model=r['model'],status=r['status'],market=r['market'],version=R['version'],logged_utc=at,espn_open=L.get('open_sp' if r['market']=='spread' else 'open_tot'),close=b['line'] if r['market']!='moneyline' else b['odds'],result=None,units=None,**b));n+=1
    return n
def grade(log,fin):
    for e in log:
        if e['result'] is None and str(e['id']) in fin:
            h,a=fin[str(e['id'])];m=(h-a)*(1 if e['side']=='home' else -1);x=m+e['line'] if e['market']=='spread' else m if e['market']=='moneyline' else ((h+a)-e['line'])*(1 if e['side']=='over' else -1)
            e['final']=f'{a}-{h}';e['result']='win' if x>0 else 'loss' if x<0 else 'push';e['units']=round(dec(e['odds'])-1,4) if x>0 else -1. if x<0 else 0.
