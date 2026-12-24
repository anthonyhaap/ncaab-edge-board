"""10,000-draw possession simulation per matchup: shared pace and shooting nights, turnovers, rebounds, threes, twos, free throws.
Extra game-to-game noise is fitted on seasons before 2026; accuracy is then checked on 2025-26 and 2026-27."""
import sys,os,json;sys.path.insert(0,os.getcwd())
import numpy as np,pandas as pd,yaml
N=yaml.safe_load(open('config.yaml'))['simulations'];D=pd.read_parquet('data/table.parquet');V=pd.read_parquet('data/features_v3.parquet').set_index('game_id').loc[D.game_id].reset_index(drop=True);D=D.reset_index(drop=True);g=np.random.default_rng(60)
def sim(i,n,k):
    v=V.loc[i];b=len(i);f=lambda c:v[c].values.astype('f4')[:,None];sh=lambda s:(g.standard_normal((b,n),'f4')*s)
    pace=np.maximum(np.rint(f('pace')+sh(k['pace'])),45).astype('i4');common=sh(k['common']);out=[]
    for s in'ha':
        P=lambda c,lo,hi:np.clip(f(f'{s}_{c}')/100,lo,hi);hot=common+sh(k['own']);tov=g.binomial(pace,np.clip(P('tov',.08,.3)+sh(.02),.02,.45));sht=np.maximum(pace-tov,20)
        tr=P('tpar',.15,.65);p3=np.clip(P('tpp',.22,.45)+hot*.9,.05,.8);e=P('efg',.35,.65);p2=np.clip((e-1.5*tr*P('tpp',.22,.45))/(1-tr)+hot,.15,.9)
        ftt=np.rint(sht*P('ftr',.12,.6)*.95).astype('i4');fga=np.maximum(sht-np.rint(.475*ftt).astype('i4'),15);miss=(fga*(1-(tr*p3+(1-tr)*p2))).clip(0);orb=g.binomial(np.rint(miss).astype('i4'),P('orb',.12,.45));fga=fga+orb
        a3=g.binomial(fga,tr);out.append(3*g.binomial(a3,p3)+2*g.binomial(fga-a3,p2)+g.binomial(ftt,.72))
    h,a=(o.astype('f4') for o in out);mu_t=(D.base_t.values[i])[:,None];mu_m=(D.base_m.values[i])[:,None]
    # real games are less spread out than independent possessions imply (score effects, late fouling), so deviations are rescaled
    m,t=h-a,h+a;m=mu_m+(m-m.mean(1,keepdims=True))*k['scale_m'];t=mu_t+(t-t.mean(1,keepdims=True))*k['scale_t'];h,a=np.rint((t+m)/2),np.rint((t-m)/2);tie=h==a;h=h+tie*np.where(g.random((b,n))<.5+D.base_m.values[i][:,None]/60,1,-1)
    return h,a
def run(ix,n,k):
    R=[]
    for j in range(0,len(ix),400):
        i=ix[j:j+400];h,a=sim(i,n,k);m,t=h-a,h+a;d=D.loc[i];sp,to=d.sp_c.values[:,None],d.tot_c.values[:,None];r=dict(game_id=d.game_id.values,season=d.season.values,home=h.mean(1),away=a.mean(1),margin=m.mean(1),total=t.mean(1),p_home=(m>0).mean(1),p_home_cover=(m+sp>0).mean(1),p_spread_push=(m+sp==0).mean(1),p_over=(t>to).mean(1),p_under=(t<to).mean(1),p_total_push=(t==to).mean(1),sd_m=m.std(1),sd_t=t.std(1),corr=[np.corrcoef(x,y)[0,1] for x,y in zip(h,a)])
        for nm,z,act in(('m',m,d.margin.values),('t',t,d.total.values)):
            for c in(50,80,95): lo,hi=np.percentile(z,[50-c/2,50+c/2],axis=1);r[f'{nm}{c}_lo'],r[f'{nm}{c}_hi']=lo,hi;r[f'{nm}{c}_in']=(act>=lo)&(act<=hi)
        R.append(pd.DataFrame(r))
    return pd.concat(R,ignore_index=True)
tr=D.index[D.season.isin([2023,2024,2025])&D.sp_c.notna()&D.tot_c.notna()].values;s=g.choice(tr,800,replace=False);tm,tt=(D.margin-D.base_m)[tr].std(),(D.total-D.base_t)[tr].std();rc=np.corrcoef((D.pts_h-(D.base_t+D.base_m)/2)[tr],(D.pts_a-(D.base_t-D.base_m)/2)[tr])[0,1];k=dict(pace=4.,own=.01,common=.012,scale_m=1.,scale_t=1.)
for _ in range(3): q=run(s,1000,k);k['scale_m']*=float(tm/q.sd_m.mean());k['scale_t']*=float(tt/q.sd_t.mean())
q=run(s,1000,k)
print('target sd margin/total/score corr',tm.round(2),tt.round(2),rc.round(3),'fitted',{a:round(b,4) for a,b in k.items()},'sim',q.sd_m.mean().round(2),q.sd_t.mean().round(2),q['corr'].mean().round(3))
ix=D.index[(D.season>=2026)&D.sp_c.notna()&D.tot_c.notna()].values;R=run(ix,N,k);R.round(4).to_parquet('data/simulations.parquet',index=False);M=R.merge(D[['game_id','margin','total']].rename(columns={'margin':'am','total':'at'}),on='game_id')
cov=pd.DataFrame([dict(season=int(y),games=len(z),**{f'{n} {c}% range holds':z[f'{a}{c}_in'].mean() for a,n in(('m','margin'),('t','total')) for c in(50,80,95)},win_brier=((z.p_home-(z.am>0))**2).mean()) for y,z in M.groupby('season')]).round(3);cov.to_csv('reports/simulation_check.csv',index=False);print(cov.T.to_string());json.dump(dict(noise=k,target_sd_margin=float(tm),target_sd_total=float(tt),score_corr_actual=float(rc),score_corr_sim=float(R['corr'].mean())),open('reports/simulation_params.json','w'))
