import http.server,json,re,sys
sh=float(sys.argv[2]) if len(sys.argv)>2 else 0
class H(http.server.BaseHTTPRequestHandler):
    def do_GET(s):
        m=re.search(r'events/(\d+)/',s.path);b={'injuries':[]}
        if m:
            i=int(m[1]);sp=[-6.5,3.5,None,'EVEN'][i%4];sp=sp+sh if isinstance(sp,float) else sp
            b={'items':[] if sp is None else [{'provider':{'name':'DraftKings'},'overUnder':145.5,'homeTeamOdds':{'moneyLine':-250,'current':{'pointSpread':{'american':f'{sp:+}' if isinstance(sp,float) else sp}}},'awayTeamOdds':{'moneyLine':200}}]}
        s.send_response(200);s.end_headers();s.wfile.write(json.dumps(b).encode())
    def log_message(s,*a): pass
http.server.HTTPServer(('127.0.0.1',int(sys.argv[1])),H).serve_forever()
