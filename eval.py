"""Run the first 25 supplied intents against a running Twiggy server.

Usage: GEMINI_API_KEY=... python eval.py --base-url http://127.0.0.1:8000
This is a reproducible smoke/evaluation harness, not a substitute for hidden tests.
"""
import argparse, json, os, statistics, time, urllib.request, urllib.error
from pathlib import Path

ROOT=Path(__file__).parent

def post(url, payload):
    req=urllib.request.Request(url,data=json.dumps(payload).encode(),headers={"Content-Type":"application/json"},method="POST")
    with urllib.request.urlopen(req,timeout=60) as r: return json.loads(r.read())

def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--base-url',default='http://127.0.0.1:8000'); ap.add_argument('--count',type=int,default=25)
    args=ap.parse_args(); base=args.base_url.rstrip('/')
    intents=json.loads((ROOT/'data'/'intents.json').read_text())[:max(25,args.count)]
    rows=[]
    for item in intents:
        started=time.perf_counter()
        try:
            token=post(base+'/api/eval/token',item['profile'])['token']
            req=urllib.request.Request(base+'/api/chat',data=json.dumps({'messages':[{'role':'user','content':item['text']}]}).encode(),
                headers={'Content-Type':'application/json','Authorization':'Bearer '+token},method='POST')
            with urllib.request.urlopen(req,timeout=60) as r: result=json.loads(r.read())
            latency=time.perf_counter()-started
            reply=result.get('reply','')
            rows.append({'id':item['id'],'ok':bool(reply),'latency_s':round(latency,3),
                'tool_calls':len(result.get('tool_trace',[])), 'prompt_tokens':result.get('usage',{}).get('prompt_tokens',0),
                'output_tokens':result.get('usage',{}).get('output_tokens',0), 'reply':reply[:240]})
        except Exception as e:
            rows.append({'id':item['id'],'ok':False,'error':str(e),'latency_s':round(time.perf_counter()-started,3),'tool_calls':0,'prompt_tokens':0,'output_tokens':0})
    ok=sum(x['ok'] for x in rows); lat=[x['latency_s'] for x in rows]
    prompt=sum(x['prompt_tokens'] for x in rows); output=sum(x['output_tokens'] for x in rows)
    inp=float(os.getenv('GEMINI_INPUT_USD_PER_MILLION','0')); out=float(os.getenv('GEMINI_OUTPUT_USD_PER_MILLION','0'))
    report={'cases':len(rows),'responses_received':ok,'response_rate':round(ok/len(rows),3) if rows else 0,
      'avg_latency_s':round(statistics.mean(lat),3) if lat else 0,'avg_tool_calls':round(statistics.mean(x['tool_calls'] for x in rows),2) if rows else 0,
      'prompt_tokens':prompt,'output_tokens':output,'estimated_cost_usd':round(prompt*inp/1_000_000+output*out/1_000_000,6),
      'cost_rates_configured':bool(inp or out),'results':rows}
    Path('eval-results.json').write_text(json.dumps(report,indent=2))
    print(json.dumps({k:v for k,v in report.items() if k!='results'},indent=2)); print('Detailed results: eval-results.json')
    if ok < len(rows): raise SystemExit(1)
if __name__=='__main__': main()
