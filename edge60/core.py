"""Odds, expected value, settlement and uncertainty. All math used anywhere in EDGE60 lives here and is tested."""
import numpy as np
from scipy.stats import norm
def dec(a): a=np.asarray(a,float);return np.where(a>0,1+a/100,1+100/np.abs(np.where(a==0,np.nan,a)))
def implied(a): return 1/dec(a)
def novig(a,b): x,y=implied(a),implied(b);return x/(x+y)
def ev(pw,pl,a): return pw*(dec(a)-1)-pl
def fair(p): p=np.asarray(p,float);return np.where(p>=.5,-100*p/(1-p),100*(1-p)/p)
def settle(x,a):
    """x = result measured from the bettor's side (margin+spread, total-line for overs, etc). Win>0, push=0."""
    x=np.asarray(x,float);return np.where(np.isnan(x),np.nan,np.where(x>0,dec(a)-1,np.where(x<0,-1.,0.)))
def cover_probs(mu,sd,line):
    """P(win),P(push) that an integer result with mean mu and spread sd exceeds `line`."""
    line=np.asarray(line,float);w=np.isclose(line%1,0);hi=norm.cdf((line+.5-mu)/sd);lo=norm.cdf((line-.5-mu)/sd);pl=np.where(w,lo,norm.cdf((line-mu)/sd));push=np.where(w,hi-lo,0.);return 1-pl-push,push
def eligible(a,r=(-150,200)): a=np.asarray(a,float);return (a>=r[0])&(a<=r[1])&(np.abs(a)>=100)
def boot(u,day,reps=2000,seed=60):
    """95% range for ROI, resampling whole days so games on one slate stay together."""
    u=np.asarray(u,float);
    if len(u)<5: return (np.nan,np.nan)
    d,i=np.unique(np.asarray(day),return_inverse=True);s=np.bincount(i,u);n=np.bincount(i);g=np.random.default_rng(seed);k=g.integers(0,len(d),(reps,len(d)));r=s[k].sum(1)/n[k].sum(1);return tuple(np.percentile(r,[2.5,97.5]))
def summary(u,odds,day,p=None,clv=None,reps=2000):
    u=np.asarray(u,float);o=np.asarray(odds,float);n=len(u)
    if n==0: return dict(n=0)
    w,l=int((u>0).sum()),int((u<0).sum());c=np.cumsum(u);dd=float((np.maximum.accumulate(np.r_[0,c])-np.r_[0,c]).max());st=mx=0
    for x in u: st=st+1 if x<0 else (st if x==0 else 0);mx=max(mx,st)
    lo,hi=boot(u,day,reps);ad=float(dec(o).mean());r=dict(n=n,wins=w,losses=l,pushes=n-w-l,win_pct=w/max(w+l,1),avg_decimal_odds=ad,break_even_pct=float(implied(o).mean()),units_risked=n,net_units=float(u.sum()),roi=float(u.mean()),roi_lo=lo,roi_hi=hi,max_drawdown=dd,longest_losing_streak=mx)
    if p is not None:
        q=u!=0;y=(u[q]>0)*1.;p=np.clip(np.asarray(p,float)[q],1e-4,1-1e-4);r.update(avg_model_p=float(p.mean()),brier=float(((p-y)**2).mean()),log_loss=float(-(y*np.log(p)+(1-y)*np.log(1-p)).mean()))
    if clv is not None: r['clv_prob_pts']=float(np.nanmean(clv)*100) if np.isfinite(clv).any() else np.nan
    return r
