"""v3 step 1: one row per game (played + upcoming) with team stats, shot profile and conditions, and one row per player-game.
Past seasons come from data/history_*.parquet; only the current season is rebuilt.
Usage: python3 prep.py <raw_dir> <pbp_dir> <out_dir> [upcoming dates...]"""
import sys,re,numpy as np,pandas as pd,pyarrow.parquet as pq,geonamescache
raw,pbpd,out=sys.argv[1:4];ups=sys.argv[4:];YS=(2027,)
ALT={('Laramie','WY'):7220,('Air Force Academy','CO'):7258,('USAF Academy','CO'):7258,('Colorado Springs','CO'):6035,('Boulder','CO'):5430,('Fort Collins','CO'):5003,('Denver','CO'):5280,('Greeley','CO'):4675,('Albuquerque','NM'):5312,('Las Cruces','NM'):3900,('Salt Lake City','UT'):4226,('Provo','UT'):4551,('Orem','UT'):4756,('Logan','UT'):4534,('Ogden','UT'):4300,('Cedar City','UT'):5846,('Saint George','UT'):2700,('St. George','UT'):2700,('Flagstaff','AZ'):6910,('Reno','NV'):4505,('Boise','ID'):2730,('Pocatello','ID'):4462,('Moscow','ID'):2579,('Bozeman','MT'):4820,('Missoula','MT'):3209,('El Paso','TX'):3740,('Lubbock','TX'):3200,('Las Vegas','NV'):2030,('Henderson','NV'):1860,('Tucson','AZ'):2390,('Pullman','WA'):2350,('Spokane','WA'):1880,('Boone','NC'):3333,('Phoenix','AZ'):1090,('Tempe','AZ'):1140,('Cheney','WA'):2350}
gc=geonamescache.GeonamesCache(min_city_population=500);geo={}
for c in sorted(gc.get_cities().values(),key=lambda c:c['population']):
    if c['countrycode']=='US':
        geo[(re.sub('[^a-z]','',c['name'].lower().replace('saint','st')),c['admin1code'])]=(c['latitude'],c['longitude'])
st={}
for (n,s),v in geo.items(): st.setdefault(s,[]).append(v)
st={k:tuple(np.median(np.array(v),0)) for k,v in st.items()}
def loc(c,s):
    if not isinstance(c,str): return (np.nan,np.nan)
    return geo.get((re.sub('[^a-z]','',c.lower().replace('saint','st')),s)) or st.get(s,(np.nan,np.nan))
GG=[];PP=[]
for y in YS:
    tb=pd.read_parquet(f'{raw}/team_box_{y}.parquet').dropna(subset=['team_score','field_goals_attempted'])
    for c in('total_turnovers','turnovers'): tb[c]=pd.to_numeric(tb[c],errors='coerce') if c in tb else np.nan
    tb['tov']=tb.total_turnovers.fillna(tb.turnovers)
    f=dict(fga='field_goals_attempted',fgm='field_goals_made',tpa='three_point_field_goals_attempted',tpm='three_point_field_goals_made',fta='free_throws_attempted',ftm='free_throws_made',orb='offensive_rebounds',drb='defensive_rebounds',tov='tov',pts='team_score',ast='assists')
    for k,v in f.items(): tb[k]=pd.to_numeric(tb[v],errors='coerce').astype(float)
    K=['game_id','team_id']+list(f)
    h=tb[tb.team_home_away=='home'][K].add_suffix('_h').rename(columns={'game_id_h':'game_id'});a=tb[tb.team_home_away=='away'][K].add_suffix('_a').rename(columns={'game_id_a':'game_id'})
    b=h.merge(a,on='game_id').drop_duplicates('game_id')
    n=pq.ParquetFile(f'{pbpd}/pbp_{y}.parquet')
    d=n.read(columns=['game_id','team_id','is_field_goal','is_made_shot','is_assisted','is_transition','is_garbage_time','shot_family','score_value','scoring_play','possession_number','offense_team_id','athlete_id_1','home_team_spread','game_spread_available','text']).to_pandas()
    sp=d.drop_duplicates('game_id')[['game_id','home_team_spread','game_spread_available']]
    sp=sp.assign(line=np.where(sp.game_spread_available.fillna(False).astype(bool),-sp.home_team_spread,np.nan))[['game_id','line']]
    for c in('is_field_goal','is_made_shot','is_assisted','is_transition','is_garbage_time','scoring_play'): d[c]=d[c].fillna(False).astype(bool)
    fg=d[d.is_field_goal];three=fg.text.str.contains('hree',na=False)
    fg=fg.assign(rim=fg.shot_family.isin(['layup','dunk','tip'])&~three,own=fg.is_made_shot&~fg.is_assisted&~fg.shot_family.isin(['tip']))
    q=fg.groupby(['game_id','team_id']).agg(n=('rim','size'),rim=('rim','sum'),made=('is_made_shot','sum'),selfm=('own','sum'),trans=('is_transition','sum'))
    q['rimm']=(fg.rim&fg.is_made_shot).groupby([fg.game_id,fg.team_id]).sum()
    ng=d[~d.is_garbage_time]
    q['cpts']=ng[ng.scoring_play].groupby(['game_id','team_id']).score_value.sum()
    cp=ng.groupby('game_id').possession_number.nunique().rename('cposs')
    q=q.reset_index()
    for s in'ha': b=b.merge(q.add_suffix('_'+s).rename(columns={f'game_id_{s}':'game_id'}),on=['game_id',f'team_id_{s}'],how='left')
    b=b.merge(cp,on='game_id',how='left').merge(sp,on='game_id',how='left')
    s=pd.read_parquet(f'{raw}/sched_{y}.parquet').drop_duplicates('game_id');s['date']=pd.to_datetime(s.game_date.astype(str));s['tip']=pd.to_datetime(s.game_date_time,utc=True)
    keep=s[['game_id','date','tip','neutral_site','conference_competition','home_id','away_id','home_location','away_location','home_conference_id','away_conference_id','venue_address_city','venue_address_state','status_period','attendance','status_type_name']]
    g=keep.merge(b,on='game_id',how='left');g['season']=y;g['played']=g.pts_h.notna()&(g.pts_h>0)
    g=g[g.played|(g.date.dt.strftime('%Y-%m-%d').isin(ups)&(g.status_type_name!='STATUS_CANCELED'))]
    GG.append(g)
    p=pd.read_parquet(f'{raw}/player_box_{y}.parquet').dropna(subset=['athlete_id'])
    N=lambda c:pd.to_numeric(p[c],errors='coerce').fillna(0.)
    p=pd.DataFrame(dict(game_id=p.game_id,season=y,date=pd.to_datetime(p.game_date.astype(str)),pid=p.athlete_id.astype('int64'),name=p.athlete_display_name,team=p.team_id,min=N('minutes'),pts=N('points'),fga=N('field_goals_attempted'),fgm=N('field_goals_made'),fta=N('free_throws_attempted'),ftm=N('free_throws_made'),orb=N('offensive_rebounds'),drb=N('defensive_rebounds'),ast=N('assists'),stl=N('steals'),blk=N('blocks'),tov=N('turnovers'),pf=N('fouls'),starter=p.starter.fillna(False).astype(bool)))
    p=p[p['min']>0]
    sm=fg[fg.own].groupby(['game_id','athlete_id_1']).size().rename('selfm').reset_index().rename(columns={'athlete_id_1':'pid'});sm['pid']=sm.pid.astype('int64')
    p=p.merge(sm,on=['game_id','pid'],how='left');p['selfm']=p.selfm.fillna(0);PP.append(p);print(y,len(g),len(p),'lines',g.line.notna().sum(),flush=True)
G=pd.concat([pd.read_parquet('data/history_games.parquet')]+GG,ignore_index=True)[GG[0].columns];P=pd.concat([pd.read_parquet('data/history_players.parquet')]+PP,ignore_index=True)
G=G[G.home_conference_id.notna()&G.away_conference_id.notna()]
# teams seen fewer than 8 times in a season are not regular D-I opponents
cnt=pd.concat([G[['season','home_id']].rename(columns={'home_id':'t'}),G[['season','away_id']].rename(columns={'away_id':'t'})]).groupby('t').size()
print('rare teams',(cnt<20).sum())
xy=np.array([loc(c,s) for c,s in zip(G.venue_address_city,G.venue_address_state)]);G['lat'],G['lon']=xy[:,0],xy[:,1]
G['alt']=[ALT.get((c,s),500) for c,s in zip(G.venue_address_city,G.venue_address_state)];G['neutral']=G.neutral_site.fillna(False).astype(bool)
hm=G[~G.neutral].groupby('home_id')[['lat','lon','alt']].agg(lambda s:s.round(3).mode().iloc[0] if s.notna().any() else np.nan)
def hav(a,b,c,d):
    a,b,c,d=map(np.radians,(a,b,c,d));return 7918*np.arcsin(np.sqrt(np.sin((c-a)/2)**2+np.cos(a)*np.cos(c)*np.sin((d-b)/2)**2))
for s,i in(('h','home_id'),('a','away_id')):
    L=hm.reindex(G[i]).to_numpy();G['mi_'+s]=np.nan_to_num(hav(L[:,0].astype(float),L[:,1].astype(float),G.lat,G.lon));G['east_'+s]=np.nan_to_num((G.lon-L[:,1].astype(float))/15);G['climb_'+s]=np.nan_to_num(np.clip(G['alt']-L[:,2].astype(float),0,None))/1000
G['tiph']=((G.tip.dt.hour+G.tip.dt.minute/60+G.lon.fillna(-90)/15)%24)
G=G.sort_values(['date','game_id']).reset_index(drop=True);G.to_parquet(f'{out}/games.parquet');P.to_parquet(f'{out}/players.parquet')
print(G.groupby('season').agg(n=('game_id','size'),lines=('line','count'),mi=('mi_a','median'),nolat=('lat',lambda s:s.isna().mean())));print(G[['tiph','climb_a']].describe())
