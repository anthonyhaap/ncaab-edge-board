"""v3 step 2: walk-forward ratings + features. Everything for a game on day D uses games before day D.
Usage: python3 features.py <dir>"""
import sys,numpy as np,pandas as pd,scipy.sparse as sp,time
from scipy.linalg import cho_factor,cho_solve
from scipy.sparse.linalg import cg
D=sys.argv[1];G=pd.read_parquet(f'{D}/games.parquet');P=pd.read_parquet(f'{D}/players.parquet')
# ---- per-game rates (both sides) ----
G['poss']=(G.fga_h-G.orb_h+G.tov_h+.475*G.fta_h+G.fga_a-G.orb_a+G.tov_a+.475*G.fta_a)/2
G['mins']=40+5*(G.status_period.fillna(2)-2).clip(lower=0);G['tempo']=G.poss*40/G.mins
G['played']&=G.poss.between(40,115)
G['total']=G.pts_h+G.pts_a;G['margin']=G.pts_h-G.pts_a
T=['eff','comp','efg','tov','orb','ftr','tpar','tpp','rim','rimp','own','trans']
for s,o in(('h','a'),('a','h')):
    f=lambda c:G[f'{c}_{s}'];cp=G.cposs.where(G.cposs>60)/2
    v=dict(eff=100*f('pts')/G.poss,comp=100*f('cpts')/cp,efg=100*(f('fgm')+.5*f('tpm'))/f('fga'),tov=100*f('tov')/G.poss,orb=100*f('orb')/(f('orb')+G[f'drb_{o}']),ftr=100*f('fta')/f('fga'),tpar=100*f('tpa')/f('fga'),tpp=100*f('tpm')/f('tpa').clip(lower=1),rim=100*f('rim')/f('n'),rimp=100*f('rimm')/f('rim').clip(lower=1),own=100*f('selfm')/f('made').clip(lower=1),trans=100*f('trans')/f('n'))
    for t in T: G[f'{t}_{s}']=v[t]
    G[f'comp_{s}']=G[f'comp_{s}'].where(G[f'comp_{s}'].between(40,180),G[f'eff_{s}'])
teams=np.unique(np.r_[G.home_id,G.away_id]);nT=len(teams);ix={t:i for i,t in enumerate(teams)};G['h']=G.home_id.map(ix);G['a']=G.away_id.map(ix)
G['hf']=np.where(G.neutral,0.,1.);Y=np.stack([np.stack([G[f'{t}_h'],G[f'{t}_a']]) for t in T],2)   # side,game,target
for k in range(len(T)):
    m=np.nanmean(Y[:,:,k]);Y[:,:,k]=np.where(np.isfinite(Y[:,:,k]),Y[:,:,k],m)
date=G.date.values.astype('datetime64[D]').astype(int);sea=G.season.values;pl=G.played.values;h=G.h.values;a=G.a.values;hf=G.hf.values;tp=G.tempo.fillna(69).values
A1=np.array([.3,.6,2,4,4,4,2,30,3,12,4,4.])   # shrinkage per target (noisier rates shrink more)
def dense(rows,day,S):
    w=.5**((day-date[rows])/HL)*np.where(sea[rows]<S,CA,1.);n=len(rows);r=np.arange(n);o=np.ones(n);k=2*nT
    X=sp.csr_matrix((np.r_[o,o,hf[rows]*30,o*30,o,o,-hf[rows]*30,o*30],(np.r_[r,r,r,r,r+n,r+n,r+n,r+n],np.r_[h[rows],nT+a[rows],r*0+k,r*0+k+1,a[rows],nT+h[rows],r*0+k,r*0+k+1])),shape=(2*n,k+2))
    W=sp.diags(np.r_[w,w]);M=(X.T@W@X).toarray();R=X.T@(W@np.r_[Y[0][rows],Y[1][rows]]);B=np.empty_like(R)
    for al in np.unique(A1):
        j=A1==al;B[:,j]=cho_solve(cho_factor(M+AS*al*np.eye(k+2)),R[:,j])
    X2=sp.csr_matrix((np.r_[o,o,o*30],(np.r_[r,r,r],np.r_[h[rows],a[rows],r*0+nT])),shape=(n,nT+1));M2=(X2.T@sp.diags(w)@X2).toarray()
    t=cho_solve(cho_factor(M2+.1*np.eye(nT+1)),X2.T@(w*tp[rows]));return B,t
# ---- players ----
P=P[P.game_id.isin(G.game_id)].copy();P['gs']=P.pts+.4*P.fgm-.7*P.fga-.4*(P.fta-P.ftm)+.7*P.orb+.3*P.drb+P.stl+.7*P.ast+.7*P.blk-.4*P.pf-P.tov
P['use']=P.fga+.44*P.fta+P.tov
gi=dict(zip(G.game_id,range(len(G))));P['g']=P.game_id.map(gi);P['side']=np.where(P.team.values==G.home_id.values[P.g],0,1)
pids=np.unique(P.pid);nP=len(pids);P['p']=np.searchsorted(pids,P.pid);tm=P.groupby(['g','side'])['min'].transform('sum');P['sh']=P['min']/tm
P=P.sort_values(['date','g']).reset_index(drop=True)
seasons=sorted(G.season.unique());tsi={(t,s):i for i,(t,s) in enumerate(sorted({(t,s) for c in('h','a') for t,s in zip(G[c],G.season)}))};nTS=len(tsi)
hs=np.array([tsi[(t,s)] for t,s in zip(h,sea)]);as_=np.array([tsi[(t,s)] for t,s in zip(a,sea)])
import os
SC=dict(zip(('team','ts','pl'),map(float,os.environ.get('SC','.55,.45,1.1').split(','))));HL=float(os.environ.get('HL','250'));CA=float(os.environ.get('CA','.3'));AS=float(os.environ.get('AS','1'));OUT=os.environ.get('OUT','features.parquet')   # prior spread / residual spread
n=len(G);r=np.arange(n);o=np.ones(n);sg=np.where(P.side.values==0,1.,-1.);c0=nT+nTS+nP
XP=sp.csr_matrix((np.r_[o*SC['team'],-o*SC['team'],o*SC['ts'],-o*SC['ts'],P.sh.values*sg*SC['pl'],hf],(np.r_[r,r,r,r,P.g.values,r],np.r_[h,a,nT+hs,nT+as_,nT+nTS+P.p.values,r*0+c0])),shape=(n,c0+1))
# margin target with garbage time discounted
mt=np.nan_to_num(.5*(G.margin.fillna(0).values)+.5*np.where(np.isfinite(G.cpts_h-G.cpts_a),G.cpts_h-G.cpts_a,G.margin.fillna(0)))
sol=None
def player_fit(rows,day,S):
    global sol
    w=.5**((day-date[rows])/HL)*np.where(sea[rows]<S,.6,1.);X=XP[rows];W=sp.diags(w);M=X.T@(W@X)+sp.identity(c0+1)
    sol,_=cg(M,X.T@(w*mt[rows]),x0=sol,rtol=1e-4,maxiter=300);return sol
# player state
class PS: __slots__=('m','sh','use','own','gs','last','gp')
box={}   # pid idx -> [weighted minutes, weighted gs, weighted use, weighted own] decays each season
roster={};lastg={};prevteam={};hist={}   # team -> {...}
by=P.groupby('g',sort=False).indices;pv={c:P[c].values for c in('p','side','min','sh','gs','use','selfm','pid')}
rate=lambda q,i,m0,pr:(box.get(q,(0,0,0,0))[i]+pr*m0)/(box.get(q,(0,0,0,0))[0]+m0)
def lineup(t,beta,S):
    R=roster.get((t,S))
    if not R: return None
    last=lastg[(t,S)];tot=sum(R.values());ids=np.array(list(R));w=np.array(list(R.values()))/tot
    v=beta[nT+nTS+ids]*SC['pl'];bx=np.array([rate(q,1,200,.28) for q in ids])*40;us=np.array([rate(q,2,150,.33) for q in ids])*40;ow=np.array([rate(q,3,150,.06) for q in ids])*40
    out=np.array([q not in last[-1] for q in ids]);out2=out&(np.array([len(last)>1 and q not in last[-2] for q in ids]))
    val=bx-bx@w                                   # value above the team's average minute
    f=dict(pr=v@w,box=bx@w,known=min(len(last),10));wa=np.where(out2,0,w);wa=wa/wa.sum() if wa.sum()>0 else w;w1=np.where(out,0,w);w1=w1/w1.sum() if w1.sum()>0 else w
    f.update(pr_av=v@wa-v@w,box_av=bx@wa-bx@w,box_av1=bx@w1-bx@w,miss=w[out].sum(),miss2=w[out2].sum())
    k=np.argsort(-us*np.sqrt(w))[:3];s=k[0];us_t=us*w;f.update(star=bx[s],star_use=us_t[s]/us_t.sum(),star_own=ow[s],star_out=float(out[s]),top3=bx[k].mean(),conc=((us_t/us_t.sum())**2).sum(),iso=(ow*w).sum(),depth=(np.sort(w)[::-1][:7]).sum(),new=sum(w[i] for i,q in enumerate(ids) if prevteam.get(q,(None,0))[0]!=t),fr=sum(w[i] for i,q in enumerate(ids) if q not in prevteam or prevteam[q][1]<S-1))
    return f
KE=['pr','box','known','pr_av','box_av','box_av1','miss','miss2','star','star_use','star_own','star_out','top3','conc','iso','depth','new','fr']
rows=[];tl={};t0=time.time();cur=None;hca={}
for day in np.unique(date):
    g=np.where(date==day)[0];S=sea[g[0]]
    if S!=cur:
        if cur is not None:
            for (t,s),R in roster.items():
                if s==cur:
                    for q in R: prevteam[q]=(t,s)
            box={q:tuple(.5*z for z in b) for q,b in box.items()}
        cur=S;tl={}
    tr=np.where(pl&(date<day)&(sea>=S-1))[0]
    if S>=2021 and len(tr)>500:
        B,tt=dense(tr,day,S);be=player_fit(tr,day,S)
        nat=tt[nT]*30
        for i in g:
            H,A=h[i],a[i];k=2*nT;off=lambda x:B[x]+B[k+1]*30;f=dict(i=i)
            ph=B[H]+B[nT+A]+30*B[k+1]+30*hf[i]*B[k];pa=B[A]+B[nT+H]+30*B[k+1]-30*hf[i]*B[k];pc=nat+tt[H]+tt[A];f.update(pace=pc)
            for j,t in enumerate(T): f['h_'+t]=ph[j];f['a_'+t]=pa[j];f['oh_'+t]=B[H,j];f['oa_'+t]=B[A,j];f['dh_'+t]=B[nT+H,j];f['da_'+t]=B[nT+A,j]
            f['pm_player']=SC['team']*(be[H]-be[A])+SC['ts']*(be[nT+hs[i]]-be[nT+as_[i]])+hf[i]*be[c0]
            for s,t in(('h',H),('a',A)):
                L=lineup(t,be,S)
                for q in KE: f[f'{q}_{s}']=L[q] if L else np.nan
                z=tl.get(t,[]);f['gp_'+s]=len(z);f['rest_'+s]=min(day-z[-1][0],8) if z else 8;f['wk_'+s]=sum(day-x[0]<=7 for x in z)
                f['form_'+s]=np.mean([x[1] for x in z[-5:]]) if z else 0;f['ft_'+s]=np.mean([x[2] for x in z[-5:]]) if z else 0;f['luck_'+s]=np.mean([x[3] for x in z[-8:]]) if z else 0;f['road_'+s]=np.mean([x[4] for x in z[-3:]]) if z else 0
            u=hca.get(H,[]);f['hca']=hf[i]*sum(u[-45:])/(len(u[-45:])+40);u=hca.get(-A-1,[]);f['rca']=hf[i]*sum(u[-45:])/(len(u[-45:])+40);rows.append(f)
    # ---- update state with this day's results ----
    pred={f['i']:f for f in rows[-len(g):]} if S>=2021 and rows else {}
    for i in g:
        if not pl[i]: continue
        f=pred.get(i);e=et=lk=0.
        if f:
            pm=f['pace']*(f['h_eff']-f['a_eff'])/100;e=G.margin.values[i]-pm;et=G.total.values[i]-f['pace']*(f['h_eff']+f['a_eff'])/100;lk=(Y[0,i,7]-f['h_tpp'])-(Y[1,i,7]-f['a_tpp'])
            if hf[i]: hca.setdefault(h[i],[]).append(e);hca.setdefault(-a[i]-1,[]).append(-e)
        for t,s,m in((h[i],1,G.mi_h.values[i]),(a[i],-1,G.mi_a.values[i])): tl.setdefault(t,[]).append((day,s*e,et,s*lk,min(m,1500)))
        J=by.get(i)
        if J is None: continue
        for sd,t in((0,h[i]),(1,a[i])):
            j=J[pv['side'][J]==sd]
            if len(j)<5: continue
            opp=a[i] if sd==0 else h[i];adj=1.
            R=roster.setdefault((t,S),{})
            for q in R: R[q]*=.85
            for x in j:
                q=pv['p'][x];R[q]=R.get(q,0)+pv['min'][x];b=box.get(q,(0,0,0,0));mm=pv['min'][x];sb=0.
                if f: sb=.004*mm*((f['oh_eff']-f['dh_eff']) if sd==1 else (f['oa_eff']-f['da_eff']))/2   # opponent strength credit
                box[q]=(b[0]+mm,b[1]+pv['gs'][x]+sb,b[2]+pv['use'][x],b[3]+pv['selfm'][x])
            z=lastg.setdefault((t,S),[]);z.append(set(pv['p'][j]));del z[:-3]
F=pd.DataFrame(rows).set_index('i')
K=['game_id','season','date','tip','home_location','away_location','neutral','conference_competition','played','margin','total','pts_h','pts_a','line','mi_h','mi_a','east_h','east_a','climb_h','climb_a','alt','tiph']
F=G[K].join(F,how='inner')
for q in('pr','box','pr_av'): 
    F['pr_diff']=(F.pr_h-F.pr_a)
F.to_parquet(f'{D}/{OUT}');print(len(F),round(time.time()-t0),'s')
F['base']=F.pace*(F.h_eff-F.a_eff)/100;F['bc']=F.pace*(F.h_comp-F.a_comp)/100;F['pp']=F.pm_player+F.pr_diff.fillna(0)
q=F[F.played];print(q.groupby('season').apply(lambda x:pd.Series({c:(x[c]-x.margin).abs().mean() for c in('base','bc','pp')}|{'line':(-x.line-x.margin).abs().mean(),'base_on_line':(x.base-x.margin)[x.line.notna()].abs().mean()}),include_groups=False).round(3))
