import json, urllib.request, urllib.parse, re
def api(path, **q):
    url = "https://www.googleapis.com/youtube/v3/" + path + "?" + urllib.parse.urlencode(q)
    return json.load(urllib.request.urlopen(urllib.request.Request(url, headers={"X-Goog-Api-Key": "dummy"}), timeout=60))
Q = {
 "chair":["국민체력100 의자 앉았다 일어서기","노인 의자 앉았다 일어나기 운동 방법","30초 의자 일어서기 검사"],
 "tandem":["일렬로 서기 균형 운동 노인","탠덤 서기 균형 검사 노인","4단계 균형 검사"],
 "single":["노인 한발 서기 균형 운동 의자","국민체력100 균형 운동 어르신"],
 "heel":["노인 발뒤꿈치 들기 운동 의자","까치발 운동 종아리 노인 방법"],
 "nfa":["국민체력100 어르신 운동처방","국민체력100 운동 동영상"],
}
out = {}
for k, qs in Q.items():
    ids = {}
    for q in qs:
        r = api("search", part="snippet", q=q, type="video", maxResults=15, regionCode="KR", relevanceLanguage="ko")
        for it in r["items"]: ids[it["id"]["videoId"]] = it["snippet"]["channelTitle"]
    vs = []
    idl = list(ids)
    for i in range(0, len(idl), 50):
        for x in api("videos", part="snippet,statistics,contentDetails", id=",".join(idl[i:i+50]))["items"]:
            vs.append(dict(id=x["id"], t=x["snippet"]["title"], ch=x["snippet"]["channelTitle"], chid=x["snippet"]["channelId"], v=int(x["statistics"].get("viewCount",0)), d=x["contentDetails"]["duration"], pub=x["snippet"]["publishedAt"][:10]))
    out[k] = sorted(vs, key=lambda r:-r["v"])
json.dump(out, open("yt.json","w"), ensure_ascii=False)
for k, vs in out.items():
    print("\n##", k)
    for r in vs[:25]: print(r["v"], r["d"], r["ch"][:14], "|", r["t"][:70], r["id"])
