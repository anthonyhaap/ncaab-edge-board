"""Build site/index.html from data/*.json"""
import json
J=lambda f:json.load(open(f'data/{f}.json'));S=J('slate');live=J('lines');log=J('picks_log');st=J('status')
for g in S['games']: g['line']=live.get(str(g['id']))
v=[e for e in log if e.get('model')=='v3'];B=[]
for t in range(5):
    b=[e for e in v if abs(e['edge'])>=t];q=[e for e in b if e['result'] in('win','loss')];B.append(dict(th=t,logged=len(b),graded=len(q),wins=sum(e['result']=='win' for e in q)))
mv=[(e['line']-e['close'])*(1 if e['pick']=='home' else -1) for e in v if e.get('result') and e['close']!=e['line']]
import os
import csv
BT={r['model']:(float(r['roi']),int(float(r['n']))) for r in csv.DictReader(open('edge60/reports/model_leaderboard.csv')) if r['timing']=='open' and r['period']=='after_development'}
CS={r['model']:(float(r['roi']),int(float(r['n']))) for r in csv.DictReader(open('edge60/reports/model_leaderboard.csv')) if r['timing']=='open' and r['period']=='current_2026_27'}
EL=J('edge60_log') if os.path.exists('data/edge60_log.json') else [];ER=[]
for m,n in(('EDGE-S2','Underdogs'),('EDGE-T2','Unders'),('EDGE-S1','Favorites'),('EDGE-T1','Overs'),('EDGE-M1','Moneyline favorites'),('EDGE-M2','Moneyline underdogs')):
    z=[e for e in EL if e['model']==m];q=[e for e in z if e['result'] in('win','loss')];ER.append([n,len(z),sum(e['result']=='win' for e in q),sum(e['result']=='loss' for e in q),round(sum(e['units'] or 0 for e in q),2),m in('EDGE-S2','EDGE-T2'),BT[m],CS[m]])
D=dict(edge60=dict(rows=ER,open=[e for e in EL if e['result'] is None][-40:]),slate=S,season=S['season'],fetched=st['at'],status=st,buckets=B,moved=[len(mv),sum(x>0 for x in mv)],backtest=dict(model_mae=8.89,market_mae=8.77,games=883,rows=[[0,883,52.0],[1,533,52.3],[2,287,54.4],[3,132,54.5],[4,67,47.8]]))
open('site/board.html','w').write(open('job/template.html').read().replace('/*__DATA__*/null',json.dumps(D).replace('</','<\\/')));import subprocess,sys;subprocess.run([sys.executable,'job/home.py'],check=True);print('page built')
