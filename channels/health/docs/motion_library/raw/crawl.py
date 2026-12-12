import re, json, subprocess, html, sys
U="https://nfa.kspo.or.kr/classroom/program/selectPrescriptionMovieList.kspo"
def get(page):
    r = subprocess.run(["curl","-s","-L","--max-time","60","-c","cj","-b","cj","-X","POST",U,
        "--data-urlencode",f"pageNo={page}","--data-urlencode","recordCountPerPage=100","--data-urlencode","movieOrder=basic","--data-urlencode","menuId="],capture_output=True)
    return r.stdout.decode("utf-8","replace")
items=json.load(open("nfa_movies.json")); page=41
while True:
    s=get(page)
    blocks=re.findall(r'fnMovieViewerOpen\(&quot;(\d+)&quot;,this\)">(.*?)</button>', s, re.S)
    if not blocks: break
    new=0
    for sn,b in blocks:
        yt=re.search(r"youtube\.com/vi/([^/]+)/",b); tit=re.search(r'class="tit">(.*?)</div>',b,re.S)
        units=[re.sub(r"\s+"," ",html.unescape(re.sub("<[^>]+>","",u))).strip() for u in re.findall(r'<li class="unit">(.*?)</li>',b,re.S)]
        d=dict(sn=sn, yt=yt.group(1) if yt else "", t=html.unescape(tit.group(1).strip()) if tit else "")
        for u in units:
            if ":" in u: k,v=u.split(":",1); d[k.strip()]=v.strip()
        if not any(x["sn"]==sn for x in items): items.append(d); new+=1
    print(page,len(blocks),new,file=sys.stderr)
    if new==0: break
    page+=1
    if page>70: break
json.dump(items,open("nfa_movies.json","w"),ensure_ascii=False)
print(len(items)); print(items[0]); print(items[-1])
