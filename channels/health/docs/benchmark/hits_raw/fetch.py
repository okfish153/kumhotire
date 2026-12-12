import json, urllib.request, urllib.parse, sys, re, statistics as st
from datetime import datetime, timezone
def api(path, **q):
    url = "https://www.googleapis.com/youtube/v3/" + path + "?" + urllib.parse.urlencode(q)
    return json.load(urllib.request.urlopen(urllib.request.Request(url, headers={"X-Goog-Api-Key": "dummy"}), timeout=60))
def dur(s):
    m = re.match(r'P(?:\d+D)?T?(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?', s); h, mi, se = [int(x or 0) for x in m.groups()]; return h*3600+mi*60+se
now = datetime(2026,12,12,tzinfo=timezone.utc)
S = json.load(open(sys.argv[1]))
names = [l.strip() for l in open(sys.argv[2]) if l.strip()]
sel = [c for c in S if any(c['title'].startswith(n) for n in names)]
print(len(sel), "channels", file=sys.stderr)
out = []
for c in sel:
    vids, tok = [], None
    for _ in range(6):
        q = dict(part="contentDetails", playlistId=c["uploads"], maxResults=50)
        if tok: q["pageToken"] = tok
        r = api("playlistItems", **q); vids += [x["contentDetails"]["videoId"] for x in r["items"]]; tok = r.get("nextPageToken")
        if not tok: break
    for i in range(0, len(vids), 50):
        for x in api("videos", part="statistics,contentDetails,snippet", id=",".join(vids[i:i+50]))["items"]:
            pub = datetime.fromisoformat(x["snippet"]["publishedAt"].replace("Z","+00:00")); s = x["statistics"]
            out.append(dict(ch=c["title"], id=x["id"], t=x["snippet"]["title"], d=dur(x["contentDetails"]["duration"]),
                v=int(s.get("viewCount",0)), l=int(s.get("likeCount",0)), c=int(s.get("commentCount",0)),
                age=(now-pub).days, pub=x["snippet"]["publishedAt"][:10]))
    print(c["title"], len(vids), file=sys.stderr)
json.dump(out, open("videos.json","w"), ensure_ascii=False)
