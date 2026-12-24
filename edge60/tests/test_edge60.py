import sys,os,json;H=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));sys.path[:0]=[H,H+'/live',H+'/models']
import numpy as np,pandas as pd,pytest,core as c,log as live
T=H+'/data/table.parquet';need=pytest.mark.skipif(not os.path.exists(T),reason='run run_research.sh first')
def test_odds_conversion():
    assert np.allclose(c.dec([-110,150,-200,100]),[1.9090909,2.5,1.5,2.0]);assert np.allclose(c.implied([-110,100]),[.5238095,.5]);assert c.novig(-110,-110)==pytest.approx(.5);assert c.fair(.6)==pytest.approx(-150);assert c.fair(.4)==pytest.approx(150)
def test_expected_value():
    assert c.ev(.5238095,.4761905,-110)==pytest.approx(0,abs=1e-6);assert c.ev(.55,.45,-110)==pytest.approx(.05,abs=1e-6);assert c.ev(.5,.4,100)==pytest.approx(.1)   # 10% push
def test_settlement_and_push():
    assert list(c.settle([3.5,-1,0],[-110,-110,-110]))==[pytest.approx(.9090909),-1.,0.];assert c.settle([1],[200])[0]==2.;assert np.isnan(c.settle([np.nan],[100])[0])
def test_push_probability():
    w,p=c.cover_probs(5,11,5);assert .03<p<.04 and w==pytest.approx((1-p)/2);w,p=c.cover_probs(5,11,5.5);assert p==0 and w<.5
def test_eligible_odds(): assert list(c.eligible([-151,-150,200,205,50]))==[False,True,True,False,False]
def test_drawdown_and_streak():
    s=c.summary([1,-1,-1,0,-1,1],[100]*6,np.arange(6),reps=10);assert s['max_drawdown']==3 and s['longest_losing_streak']==3 and s['pushes']==1
def test_missing_data_gives_no_pick():
    e={'margin':dict(sd=11,num=[-5,5],shift={'C_matchup':[3,3]})};r=dict(model='EDGE-S2',market='spread',candidate='C_matchup',ev_threshold=.05);assert live.price(r,dict(sp=4.5,ph=None,pa=-110),e) is None;assert live.price(r,dict(sp=4.5,ph=-110,pa=-110),{}) is None;assert live.price(r,dict(sp=4.5,ph=-110,pa=-110),e)['side']=='home'
def test_live_grading():
    g=[dict(id=1,side='away',market='spread',line=3.5,odds=-110,result=None),dict(id=1,side='under',market='total',line=140,odds=-105,result=None),dict(id=1,side='home',market='moneyline',line=0,odds=150,result=None)];live.grade(g,{'1':[70,67]});assert [x['result'] for x in g]==['win','win','win'];assert g[2]['units']==1.5
def test_pick_is_logged_once_and_never_changed():
    g=dict(id=9,date='d',tip='t',home='A',away='B');sh={'9':{'margin':dict(sd=11,num=[-9,9],shift={x['candidate']:[4,4] for x in live.R['rules']})}};L=[];live.run(g,dict(sp=4.5,ph=-110,pa=-110),'t1',L,sh);a=json.dumps([{k:v for k,v in x.items() if k!='close'} for x in L]);live.run(g,dict(sp=2.5,ph=-120,pa=100),'t2',L,sh);assert L and a==json.dumps([{k:v for k,v in x.items() if k!='close'} for x in L]);assert L[0]['close']==2.5
@need
def test_no_duplicate_games(): d=pd.read_parquet(T,columns=['game_id']);assert d.game_id.is_unique
@need
def test_training_precedes_prediction():
    d=pd.read_parquet(T,columns=['season','date']);g=d.groupby('season').date.agg(['min','max']);assert (g['max'].shift(1).dropna().values<g['min'].iloc[1:].values).all()
@need
def test_rolling_form_ignores_the_game_itself():
    d=pd.read_parquet(T,columns=['season','date','home_id','away_id','r5_h','r5_a']);x=pd.concat([d[['season','date','home_id','r5_h']].set_axis(['s','d','t','r'],axis=1),d[['season','date','away_id','r5_a']].set_axis(['s','d','t','r'],axis=1)]).sort_values('d');assert (x.groupby(['t','s']).r.first().abs()<1e-9).all()
@need
def test_locked_predictions_use_no_result_columns():
    s=json.load(open(H+'/data/feature_sets.json'));bad={'margin','total','pts_h','pts_a','x','u'};assert not bad&set(s['margin']+s['total'])
