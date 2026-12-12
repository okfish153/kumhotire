import json, urllib.request, urllib.parse, sys, re, statistics as st
from datetime import datetime, timezone
from collections import defaultdict
def api(path, **q):
    url = "https://www.googleapis.com/youtube/v3/" + path + "?" + urllib.parse.urlencode(q)
    return json.load(urllib.request.urlopen(urllib.request.Request(url, headers={"X-Goog-Api-Key": "dummy"}), timeout=60))
def dur(s):
    m = re.match(r'P(?:\d+D)?T?(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?', s); h, mi, se = [int(x or 0) for x in m.groups()]; return h*3600+mi*60+se
D = sys.argv[1]; sel = json.load(open(f"{D}/sel.json")); now = datetime(2026,12,12,tzinfo=timezone.utc)
res = {}
for name, c in sel.items():
    vids, tok = [], None
    for _ in range(6):
        q = dict(part="contentDetails", playlistId=c["uploads"], maxResults=50)
        if tok: q["pageToken"] = tok
        r = api("playlistItems", **q); vids += [x["contentDetails"]["videoId"] for x in r["items"]]; tok = r.get("nextPageToken")
        if not tok: break
    rows = []
    for i in range(0, len(vids), 50):
        for x in api("videos", part="statistics,contentDetails,snippet", id=",".join(vids[i:i+50]))["items"]:
            pub = datetime.fromisoformat(x["snippet"]["publishedAt"].replace("Z","+00:00"))
            rows.append(dict(id=x["id"], t=x["snippet"]["title"], d=dur(x["contentDetails"]["duration"]), v=int(x["statistics"].get("viewCount",0)),
                             c=int(x["statistics"].get("commentCount",0)), age=(now-pub).days, ym=x["snippet"]["publishedAt"][:7]))
    longs = [r for r in rows if r["d"] >= 300 and r["age"] >= 14]
    shorts = [r for r in rows if r["d"] < 180]
    bym = defaultdict(list)
    for r in longs: bym[r["ym"]].append(r["v"])
    months = sorted(bym)[-14:]
    med = st.median(r["v"] for r in longs)
    mid = sorted(longs, key=lambda r: abs(r["v"]-med))[0]
    top = sorted(longs, key=lambda r: -r["v"])
    res[name] = dict(n=len(rows), n_long=len(longs), n_short=len(shorts), med=med, mid=mid, top=top[:8], bottom=top[-5:],
                     months={m: (len(bym[m]), int(st.median(bym[m]))) for m in months}, avg_len=st.median(r["d"] for r in longs)/60,
                     short_med=st.median(r["v"] for r in shorts) if shorts else 0)
    print(f"\n### {name}  (영상 {len(rows)}편 중 롱폼 {len(longs)}, 쇼츠 {len(shorts)} 쇼츠중앙 {res[name]['short_med']:.0f})  롱폼 중앙 {med:.0f}, 길이 중앙 {res[name]['avg_len']:.0f}분")
    print("  월별(편수, 중앙):", " ".join(f"{m[2:]}:{n}/{v//1000}k" for m,(n,v) in res[name]["months"].items()))
    print("  중앙 영상:", mid["v"], mid["id"], mid["t"][:60])
    for r in top[:5]: print("  상위", r["v"], r["d"]//60, "분", r["t"][:60])
    for r in top[-3:]: print("  하위", r["v"], r["t"][:60])
json.dump(res, open(f"{D}/deep.json","w"), ensure_ascii=False)
