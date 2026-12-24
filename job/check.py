"""Confirm ESPN still answers with a line in the expected shape, using a finished game."""
import json,urllib.request
i=401920896;u=f'https://sports.core.api.espn.com/v2/sports/basketball/leagues/mens-college-basketball/events/{i}/competitions/{i}/odds'
j=json.load(urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'Mozilla/5.0'}),timeout=20));h=j['items'][0]['homeTeamOdds']
print('ESPN check:',j['items'][0]['provider']['name'],'current',h['current']['pointSpread'].get('american'),'close',h.get('close',{}).get('pointSpread',{}).get('american'))
