import json, urllib.request, urllib.parse, concurrent.futures as cf, re
def api(path, **q):
    url = "https://www.googleapis.com/youtube/v3/" + path + "?" + urllib.parse.urlencode(q)
    return json.load(urllib.request.urlopen(urllib.request.Request(url, headers={"X-Goog-Api-Key": "dummy"}), timeout=60))
R = json.load(open("classified.json"))
ko = lambda t: re.search("[가-힣]", t)
E = [r for r in R if r["topic"]=="운동" and ko(r["t"]) and r["c"]>=40]
E = sorted(E, key=lambda r:-r["c"])[:45]
def get(r):
    out, tok = [], None
    for _ in range(2):
        q = dict(part="snippet", videoId=r["id"], maxResults=100, order="relevance", textFormat="plainText")
        if tok: q["pageToken"] = tok
        try: x = api("commentThreads", **q)
        except Exception: break
        out += [(it["snippet"]["topLevelComment"]["snippet"]["textDisplay"][:300], it["snippet"]["topLevelComment"]["snippet"]["likeCount"]) for it in x.get("items",[])]
        tok = x.get("nextPageToken")
        if not tok: break
    return r, out
res = []
with cf.ThreadPoolExecutor(8) as ex:
    for r, cs in ex.map(get, E): res.append(dict(id=r["id"], t=r["t"], ch=r["ch"], v=r["v"], g=r["g"], cm=cs))
json.dump(res, open("excm.json","w"), ensure_ascii=False)
print(len(res), sum(len(x["cm"]) for x in res))
for x in res[:45]: print(x["g"], x["v"], len(x["cm"]), x["ch"][:8], x["t"][:50])
