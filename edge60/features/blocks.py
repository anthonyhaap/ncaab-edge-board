"""v3 step 3: combine features. Model chosen on 2023-2026 (each predicted from earlier seasons only)."""
import numpy as np,pandas as pd,json
from sklearn.linear_model import RidgeCV
from sklearn.ensemble import HistGradientBoostingRegressor as HG
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
def build(F):
    X=pd.DataFrame(index=F.index);N=lambda c:F[c].astype(float)
    early=1/(1+(F.gp_h+F.gp_a)/10);X['base']=F.pace*(F.h_eff-F.a_eff)/100;X['comp']=F.pace*(F.h_comp-F.a_comp)/100;X['pp']=F.pm_player+(F.pr_h-F.pr_a).fillna(0)
    X['base_e']=X.base*early;X['pp_e']=X.pp*early
    G={'ratings':['base','base_e','comp'],'players':['pp','pp_e']}
    def add(g,k,v,): X[k]=v;G.setdefault(g,[]).append(k)
    for c in('box','star','top3'): v=N(c+'_h')-N(c+'_a');add('players',c+'_d',v.fillna(0));add('players',c+'_de',v.fillna(0)*early)
    for c in('new','fr','depth'): v=(N(c+'_h')-N(c+'_a')).fillna(0);add('players',c+'_de',v*early)
    for c in('pr_av','box_av','box_av1','miss','miss2','star_out'): add('absences',c+'_d',(N(c+'_h')-N(c+'_a')).fillna(0))
    for c in('star_use','star_own','conc','iso'): add('isolation',c+'_d',(N(c+'_h')-N(c+'_a')).fillna(0))
    # isolation scorers against defenses that do / do not force self-created shots
    z=lambda s:((s-s.mean())/s.std()).fillna(0)
    add('isolation','iso_match',z(N('star_own_h'))*z(F.da_own)-z(N('star_own_a'))*z(F.dh_own));add('isolation','star_def',z(N('star_use_h'))*z(F.da_eff)-z(N('star_use_a'))*z(F.dh_eff))
    for t in('efg','tov','orb','ftr','tpar','tpp','rim','rimp','own','trans'): add('teamstats',t+'_d',F['h_'+t]-F['a_'+t])
    for t in('tpar','rim','orb','tov','own','trans','ftr'): add('matchup',t+'_x',z(F['oh_'+t])*z(F['da_'+t])-z(F['oa_'+t])*z(F['dh_'+t]))
    add('matchup','three_vs_perim',z(F.oh_tpar)*z(F.da_tpp)-z(F.oa_tpar)*z(F.dh_tpp));add('matchup','rim_vs_rimd',z(F.oh_rim)*z(F.da_rimp)-z(F.oa_rim)*z(F.dh_rimp));add('matchup','pace_gap',X.base*z(F.pace))
    add('form','form_d',F.form_h-F.form_a);add('form','luck_d',F.luck_h-F.luck_a)
    add('conditions','neutral',F.neutral.astype(float));add('conditions','hca',F.hca);add('conditions','rca',F.rca);add('conditions','rest_d',F.rest_h-F.rest_a);add('conditions','b2b_d',(F.rest_h<=1)*1.-(F.rest_a<=1)*1.);add('conditions','wk_d',F.wk_h-F.wk_a);add('conditions','road_d',np.log1p(F.road_h)-np.log1p(F.road_a))
    add('conditions','miles',np.log1p(F.mi_a)-np.log1p(F.mi_h));add('conditions','tz',F.east_a.abs()-F.east_h.abs());add('conditions','east',F.east_a-F.east_h);add('conditions','climb',F.climb_a-F.climb_h)
    add('conditions','early_tip',((F.tiph<13)&(F.tiph>8))*1.);add('conditions','late_tz',(F.tiph>=20)*(F.east_a-F.east_h));add('conditions','conf',F.conference_competition.fillna(False).astype(float));add('conditions','lowdata',early)
    T=pd.DataFrame(index=F.index);T['t']=F.pace*(F.h_eff+F.a_eff)/100;T['pace']=F.pace;T['tc']=F.pace*(F.h_comp+F.a_comp)/100
    for t in('efg','tov','orb','ftr','tpar','tpp','rim','own','trans'): T[t]=F['h_'+t]+F['a_'+t]
    for c in('form','rest','wk'): pass
    T['ft']=F.ft_h+F.ft_a;T['rest']=F.rest_h+F.rest_a;T['b2b']=(F.rest_h<=1)*1+(F.rest_a<=1);T['early']=early;T['neutral']=F.neutral*1.;T['conf']=F.conference_competition.fillna(False).astype(float);T['alt']=F['alt']/1000;T['miss']=(N('miss_h')+N('miss_a')).fillna(0);T['absm']=X.base.abs();T['box']=(N('box_h')+N('box_a')).fillna(20);T['mi']=np.log1p(F.mi_a)
    T['month']=F.date.dt.dayofyear.map(lambda d:d-366 if d>200 else d)
    return X.astype(float),T.astype(float),G
lin=lambda:make_pipeline(StandardScaler(),RidgeCV(alphas=np.logspace(0,4,13)))
class Blend:
    """linear model + small boosted trees on what it misses"""
    def __init__(s,k): s.k=k
    def fit(s,X,y): s.l=lin().fit(X,y);s.g=HG(max_depth=3,learning_rate=.03,max_iter=120,min_samples_leaf=150,l2_regularization=5,random_state=0).fit(X,y-s.l.predict(X)) if s.k else None;return s
    def predict(s,X): return s.l.predict(X)+(s.k*s.g.predict(X) if s.k else 0)
if __name__=='__main__':
    F=pd.read_parquet('features.parquet');F=F[F.played&(F.season<=2026)];X,T,G=build(F);y=F.margin.values;S=F.season.values;VS=(2023,2024,2025,2026)
    def wf(cols,k=0,X=X,y=y):
        out=np.full(len(y),np.nan)
        for s in VS: out[S==s]=Blend(k).fit(X.loc[S<s,cols],y[S<s]).predict(X.loc[S==s,cols])
        return out
    ok=np.isin(S,VS);mae=lambda p,y=y:[round(np.abs(p-y)[S==s].mean(),3) for s in VS]+[round(np.abs(p-y)[ok].mean(),4)]
    base=G['ratings'];print('ratings only',mae(wf(base)))
    for g in G:
        if g!='ratings': print(' + '+g,mae(wf(base+G[g])))
    al=sum(G.values(),[]);print('everything',mae(wf(al)))
    for g in G:
        if g!='ratings': print(' everything minus '+g,mae(wf([c for c in al if c not in G[g]])))
    for k in(.5,1): print('everything+trees',k,mae(wf(al,k)))
    yt=F.total.values;TT=list(T)
    print('TOTAL raw',mae(T.t.values,yt));print('total linear',mae(wf(TT,0,T,yt),yt));print('total trees',mae(wf(TT,1,T,yt),yt))
