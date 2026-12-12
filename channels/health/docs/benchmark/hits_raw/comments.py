import json, urllib.request, urllib.parse, random, sys, concurrent.futures as cf
def api(path, **q):
    url = "https://www.googleapis.com/youtube/v3/" + path + "?" + urllib.parse.urlencode(q)
    return json.load(urllib.request.urlopen(urllib.request.Request(url, headers={"X-Goog-Api-Key": "dummy"}), timeout=60))
R = json.load(open("classified.json"))
H = sorted([r for r in R if r["g"]=="h" and r["c"]>=50], key=lambda r:-r["ratio"]*0+ -r["v"])[:45]
chs = {r["ch"] for r in H}
random.seed(2)
N = random.sample([r for r in R if r["g"]=="n" and r["ch"] in chs and r["c"]>=30], 35)
def get(r):
    try:
        x = api("commentThreads", part="snippet", videoId=r["id"], maxResults=60, order="relevance", textFormat="plainText")
        return r["id"], [it["snippet"]["topLevelComment"]["snippet"]["textDisplay"][:300] for it in x.get("items",[])]
    except Exception as e: return r["id"], []
out = {}
with cf.ThreadPoolExecutor(8) as ex:
    for i, cs in ex.map(get, H+N): out[i] = cs
json.dump(dict(H=H, N=N, cm=out), open("comments.json","w"), ensure_ascii=False)
print(len(H), len(N), sum(1 for v in out.values() if v))
