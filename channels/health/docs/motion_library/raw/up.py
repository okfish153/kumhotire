import json, urllib.request, urllib.parse
def api(path, **q):
    url = "https://www.googleapis.com/youtube/v3/" + path + "?" + urllib.parse.urlencode(q)
    return json.load(urllib.request.urlopen(urllib.request.Request(url, headers={"X-Goog-Api-Key": "dummy"}), timeout=60))
import re, sys
seed = ["VGjc4mach_U","O-mLDG8d-Os","22UHjU8e2aM","0Hg6Ctkecsk","v0Z0r_VCcRI","-yUpsFv-p54"]
chs = {x["snippet"]["channelId"]:x["snippet"]["channelTitle"] for x in api("videos", part="snippet", id=",".join(seed))["items"]}
KW = re.compile(r"스트레칭|준비운동|정리운동|유연|인터벌|걷기|단계|어운완|근력|체중|비만|살|강도|운동법|하체|어깨|목|허리")
out=[]
for cid, name in chs.items():
    pl = "UU"+cid[2:]; tok=None; n=0
    while n < 12:
        q=dict(part="snippet", playlistId=pl, maxResults=50)
        if tok: q["pageToken"]=tok
        r = api("playlistItems", **q); n+=1
        for it in r["items"]:
            t=it["snippet"]["title"]; vid=it["snippet"]["resourceId"]["videoId"]
            if KW.search(t): out.append((name,vid,t))
        tok=r.get("nextPageToken")
        if not tok: break
json.dump(out, open("uploads.json","w"), ensure_ascii=False)
for o in out: print(o[0][:10],o[1],o[2][:70])
