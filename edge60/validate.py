"""DuckDB integrity checks on the processed table. Usage: cd edge60 && python3 validate.py"""
import duckdb;q=lambda s:duckdb.sql(s).fetchall()[0][0];T="'data/table.parquet'";O="'data/odds.parquet'"
C={'duplicate games':f'select count(*)-count(distinct game_id) from {T}','score mismatch':f'select count(*) from {T} where margin<>pts_h-pts_a or total<>pts_h+pts_a','tied finals':f'select count(*) from {T} where margin=0','odds without a game':f'select count(*) from {O} o anti join {T} t using(game_id) where o.season>2020','same team twice in a game':f'select count(*) from {T} where home_id=away_id'}
bad=0
for k,s in C.items(): n=q(s);print(f'{k}: {n}');bad+=n if k!='odds without a game' else 0
raise SystemExit(1 if bad else 0)
