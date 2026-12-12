import json, urllib.request, urllib.parse, sys, re, statistics as st
from datetime import datetime, timezone
def api(path, **q):
    url = "https://www.googleapis.com/youtube/v3/" + path + "?" + urllib.parse.urlencode(q)
    return json.load(urllib.request.urlopen(urllib.request.Request(url, headers={"X-Goog-Api-Key": "dummy"}), timeout=60))
def dur(s):
    m = re.match(r'P(?:\d+D)?T?(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?', s); h, mi, se = [int(x or 0) for x in m.groups()]; return h*3600+mi*60+se
D=sys.argv[1]; ch=json.load(open(f"{D}/channels.json")); ids=list(ch); now=datetime(2026,12,12,tzinfo=timezone.utc)
young=[]
for i in range(0,len(ids),50):
    for it in api("channels", part="snippet,statistics,contentDetails", id=",".join(ids[i:i+50]))["items"]:
        cr=it["snippet"]["publishedAt"][:10]; s=it["statistics"]
        if cr>="2025-09-01" and int(s.get("subscriberCount",0))>=5000:
            young.append((it["snippet"]["title"], cr, int(s.get("subscriberCount",0)), it["contentDetails"]["relatedPlaylists"]["uploads"]))
print("신생", len(young))
res=[]
for t,cr,subs,up in young:
    vids=[x["contentDetails"]["videoId"] for x in api("playlistItems",part="contentDetails",playlistId=up,maxResults=50)["items"]]
    rows=[]
    for x in api("videos",part="statistics,contentDetails,snippet",id=",".join(vids))["items"]:
        pub=datetime.fromisoformat(x["snippet"]["publishedAt"].replace("Z","+00:00"))
        rows.append((int(x["statistics"].get("viewCount",0)), dur(x["contentDetails"]["duration"]), (now-pub).days, x["snippet"]["title"]))
    L=[r for r in rows if r[1]>=300 and r[2]>=14]
    if len(L)<5: continue
    vs=sorted(r[0] for r in L); top=vs[-1]
    res.append((t,cr,subs,len(L),st.median(vs),vs[len(vs)//4],top,top/sum(vs),sorted(L)[-1][3][:40]))
res.sort(key=lambda r:-r[4])
for r in res[:30]: print(f"{r[0][:16]:<18}{r[1]} 구독{r[2]:>7} 롱폼{r[3]:>3} 중앙{r[4]:>8.0f} 25%{r[5]:>7} 1위{r[6]:>8} 1위몫{r[7]:.2f} | {r[8]}")
