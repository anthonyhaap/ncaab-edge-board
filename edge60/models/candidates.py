"""Competing models. Each learns only the gap between the market and the result, so 'no edge' means predicting zero.
fit_predict(train, test, market, sets) -> {name: predicted shift in points}; market is 'margin' or 'total'."""
import numpy as np,pandas as pd,warnings
from sklearn.linear_model import RidgeCV,LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.ensemble import HistGradientBoostingRegressor
from scipy.stats import norm
warnings.filterwarnings('ignore')
PARAMS=dict(ridge_alphas=[10**k for k in(1,2,2.5,3,3.5,4,4.5,5)],hgb=dict(max_depth=3,learning_rate=.03,max_iter=120,min_samples_leaf=300,l2_regularization=20,random_state=60),
 lgbm=dict(n_estimators=150,learning_rate=.02,num_leaves=7,min_child_samples=400,reg_lambda=50,subsample=.7,subsample_freq=1,colsample_bytree=.4,random_state=60,verbose=-1,n_jobs=2),
 cat=dict(iterations=200,learning_rate=.03,depth=4,l2_leaf_reg=50,random_seed=60,verbose=0,thread_count=2),logit_C=.001)
R=lambda:make_pipeline(StandardScaler(),RidgeCV(alphas=PARAMS['ridge_alphas']))
def fit_predict(a,b,market,S,trees=True):
    k='margin' if market=='margin' else 'total';mk='mkt_'+k;res=(a[k]-a[mk]).values;pre='m_' if k=='margin' else 't_';base='base_m' if k=='margin' else 'base_t'
    f=lambda d,c:pd.concat([d[c],pd.DataFrame({'gap':d[base]-d[mk],'mk':d[mk],'amk':d[mk].abs()},index=d.index)],axis=1).fillna(0)
    al=S[k];core=[c for c in al if c in('m_base','m_base_e','m_comp','m_pp','m_pp_e','t_t','t_tc','t_pace')]
    P={'A_market':np.zeros(len(b)),'B_efficiency':(b[base]-b[mk]).values}
    P['B_efficiency_shrunk']=R().fit(f(a,core),res).predict(f(b,core))
    if k=='margin':
        for n,c in(('C_matchup',core+S['matchup']),('D_situational',core+S['situational'])): P[n]=R().fit(f(a,c),res).predict(f(b,c))
    else:
        c=core+[x for x in al if x[2:] in('orb','tov','ftr','tpar','tpp','rim','own','trans','efg')];P['C_matchup']=R().fit(f(a,c),res).predict(f(b,c));c=core+[x for x in al if x[2:] in('rest','b2b','early','neutral','conf','alt','miss','mi','month')];P['D_situational']=R().fit(f(a,c),res).predict(f(b,c))
    A,B=f(a,al),f(b,al);P['E_ridge']=R().fit(A,res).predict(B);q=res!=0
    p=make_pipeline(StandardScaler(),LogisticRegression(C=PARAMS['logit_C'],max_iter=500)).fit(A[q],res[q]>0).predict_proba(B)[:,1];P['E_logistic']=norm.ppf(np.clip(p,.02,.98))*res.std()
    if not trees: return P,float(res.std())
    from lightgbm import LGBMRegressor
    from catboost import CatBoostRegressor
    P['E_gradient_boosting']=HistGradientBoostingRegressor(**PARAMS['hgb']).fit(A,res).predict(B)
    P['E_lightgbm']=LGBMRegressor(**PARAMS['lgbm']).fit(A,res).predict(B);P['E_catboost']=CatBoostRegressor(**PARAMS['cat']).fit(A,res).predict(B)
    return P,float(res.std())
