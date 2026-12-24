"""Build site/teams.html: how every Division I team has done against the model and the spread this season. Usage: python3 job/teams.py <work_dir>"""
import sys,os,json,re,pandas as pd,numpy as np
from math import comb
W=sys.argv[1];F=pd.read_parquet(f'{W}/pred.parquet');F=F[F.played.astype(bool)].merge(pd.read_parquet(f'{W}/games.parquet',columns=['game_id','home_id','away_id']),on='game_id').sort_values(['date','game_id'])
S=pd.read_parquet(f'{W}/raw/sched_2027.parquet').drop_duplicates('game_id');CN={1:'America East',2:'ACC',3:'Atlantic 10',4:'Big East',5:'Big Sky',6:'Big South',7:'Big Ten',8:'Big 12',9:'Big West',10:'CAA',11:'Conference USA',12:'Ivy League',13:'MAAC',14:'MAC',16:'MEAC',18:'Missouri Valley',19:'NEC',20:'Ohio Valley',21:'Pac-12',22:'Patriot League',23:'SEC',24:'Southern',25:'Southland',26:'SWAC',27:'Sun Belt',29:'West Coast',30:'United Athletic',44:'Mountain West',45:'Horizon',46:'Atlantic Sun',49:'Summit League',62:'American'}
cf={};nm={}
for a in('home','away'):
    for t,c,n in zip(S[a+'_id'],S[a+'_conference_id'],S[a+'_location']):
        if c==c: cf[int(t)]=CN.get(int(c),'Other');nm[int(t)]=n
T={}
for r in F.itertuples():
    for t,o,sg,ven in((r.home_id,r.away_location,1,'vs' if r.neutral else 'home'),(r.away_id,r.home_location,-1,'vs' if r.neutral else 'away')):
        m=int(r.margin*sg);e=round(float(r.m3*sg),1);l=None if r.line!=r.line else float(r.line*sg);T.setdefault(int(t),[]).append([r.date.strftime('%b %-d'),o,ven,int(r.pts_h if sg==1 else r.pts_a),int(r.pts_a if sg==1 else r.pts_h),e,l,round(m-e,1),None if l is None else (0 if m+l==0 else 1 if m+l>0 else -1)])
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));import why
GG=pd.read_parquet(f'{W}/games.parquet');gp=pd.concat([pd.DataFrame(dict(game_id=F.game_id,t=F[k],gap=(F.margin-F.m3)*x)) for k,x in(('home_id',1),('away_id',-1))])
Y=why.reasons(F.drop(columns=['home_id','away_id']),GG,pd.read_parquet(f'{W}/players.parquet'),gp)
R=[]
for t,g in T.items():
    n=len(g);b=sum(x[7]>0 for x in g);c=[x[8] for x in g if x[8]];R.append(dict(id=t,name=nm.get(t,str(t)),conf=cf.get(t,'Other'),n=n,w=sum(x[3]>x[4] for x in g),b=b,bp=round(b/n,4),avg=round(float(np.mean([x[7] for x in g])),1),cw=sum(x>0 for x in c),cl=sum(x<0 for x in c),l5=[1 if x[7]>0 else 0 for x in g[-5:]],g=g[::-1],**Y.get(t,dict(why=[],line=[]))))
q=[r for r in R if r['n']>=8];hot=sum(r['bp']>=.75 for r in q);exp=sum(sum(comb(r['n'],k) for k in range(int(np.ceil(.75*r['n']-1e-9)),r['n']+1))/2**r['n'] for r in q)
D=dict(through=F.date.max().strftime('%B %-d, %Y'),teams=R,hot=hot,expected=round(exp),n=len(q));open('site/teams.html','w').write(open('job/teams_template.html').read().replace('/*__DATA__*/null',json.dumps(D,separators=(',',':')).replace('</','<\\/')))
print('teams page',len(R),'teams; 75%+:',hot,'expected by luck',round(exp,1))
