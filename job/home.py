"""Build site/index.html, the front page for friends, from data/*.json"""
import json,os
J=lambda f:json.load(open(f'data/{f}.json'));S=J('slate');L=J('edge60_log') if os.path.exists('data/edge60_log.json') else []
c=lambda m,r:sum(e['model']==m and e['result']==r for e in L)
D=dict(games=S['games'],winners=S['winners'],fav=S['season']['fav_pct'],live=[[n,c(m,'win'),c(m,'loss')] for m,n in(('EDGE-S2','Underdogs against the spread'),('EDGE-T2','Low-scoring games (unders)'))])
for g in D['games']: g.pop('why',None);g.pop('line',None)
open('site/index.html','w').write(open('job/home_template.html').read().replace('/*__DATA__*/null',json.dumps(D,separators=(',',':')).replace('</','<\\/')))
