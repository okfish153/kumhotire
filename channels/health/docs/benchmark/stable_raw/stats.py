import json, urllib.request, urllib.parse, sys, re, statistics as st
from datetime import datetime, timezone
def api(path, **q):
    url = "https://www.googleapis.com/youtube/v3/" + path + "?" + urllib.parse.urlencode(q)
    return json.load(urllib.request.urlopen(urllib.request.Request(url, headers={"X-Goog-Api-Key": "dummy"}), timeout=60))
def dur(s):
    m = re.match(r'P(?:\d+D)?T?(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?', s); h, mi, se = [int(x or 0) for x in m.groups()]; return h*3600+mi*60+se
D = sys.argv[1]
ch = json.load(open(f"{D}/channels.json"))
ids = list(ch); info = {}
for i in range(0, len(ids), 50):
    r = api("channels", part="snippet,statistics,contentDetails", id=",".join(ids[i:i+50]))
    for it in r.get("items", []):
        s = it["statistics"]
        info[it["id"]] = dict(title=it["snippet"]["title"], handle=it["snippet"].get("customUrl",""),
            created=it["snippet"]["publishedAt"][:10], subs=int(s.get("subscriberCount", 0)),
            views=int(s.get("viewCount", 0)), videos=int(s.get("videoCount", 0)),
            uploads=it["contentDetails"]["relatedPlaylists"]["uploads"], hits=ch[it["id"]]["hits"])
now = datetime(2026, 12, 12, tzinfo=timezone.utc)
cand = [c for c, v in info.items() if v["subs"] >= 30000 and v["videos"] >= 30 and (now - datetime.fromisoformat(v["created"]+"T00:00:00+00:00")).days >= 365]
print("후보", len(cand), file=sys.stderr)
out = []
for c in cand:
    v = info[c]
    try:
        vids = []; tok = None
        for _ in range(2):  # 최근 100편
            q = dict(part="contentDetails", playlistId=v["uploads"], maxResults=50)
            if tok: q["pageToken"] = tok
            r = api("playlistItems", **q); vids += [x["contentDetails"]["videoId"] for x in r["items"]]; tok = r.get("nextPageToken")
            if not tok: break
        rows = []
        for i in range(0, len(vids), 50):
            r = api("videos", part="statistics,contentDetails,snippet", id=",".join(vids[i:i+50]))
            for x in r["items"]:
                pub = datetime.fromisoformat(x["snippet"]["publishedAt"].replace("Z", "+00:00"))
                rows.append(dict(id=x["id"], t=x["snippet"]["title"], d=dur(x["contentDetails"]["duration"]),
                    v=int(x["statistics"].get("viewCount", 0)), age=(now-pub).days, pub=x["snippet"]["publishedAt"][:10]))
        longs = [r for r in rows if r["d"] >= 300 and r["age"] >= 14]
        if len(longs) < 10: continue
        vs = sorted(r["v"] for r in longs)
        med = st.median(vs)
        recent = [r["v"] for r in longs if r["age"] <= 180]
        older = [r["v"] for r in longs if r["age"] > 180]
        v.update(n_long=len(longs), med=med, p25=vs[len(vs)//4], p75=vs[3*len(vs)//4], top=vs[-1],
                 share_top=vs[-1]/sum(vs), med_recent=st.median(recent) if recent else 0, n_recent=len(recent),
                 med_older=st.median(older) if older else 0, avg_len=st.median(r["d"] for r in longs)/60,
                 per_month=len([r for r in rows if r["age"] <= 90])/3, sample=sorted(longs, key=lambda r: -r["v"])[:5], id=c)
        out.append(v)
    except Exception as e:
        print("ERR", v["title"], e, file=sys.stderr)
json.dump(out, open(f"{D}/stats.json", "w"), ensure_ascii=False)
out.sort(key=lambda v: -v["med_recent"])
print(f"{'채널':<22}{'구독':>8}{'개설':>11}{'편/월':>6}{'길이':>5}{'중앙':>9}{'최근6개월중앙':>12}{'25%':>8}{'75%':>9}{'1위몫':>6}")
for v in out[:45]:
    print(f"{v['title'][:20]:<22}{v['subs']:>8}{v['created']:>11}{v['per_month']:>6.1f}{v['avg_len']:>5.0f}{v['med']:>9.0f}{v['med_recent']:>12.0f}({v['n_recent']}){v['p25']:>8}{v['p75']:>9}{v['share_top']:>6.2f}")
