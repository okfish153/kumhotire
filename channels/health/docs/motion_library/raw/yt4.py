import json, urllib.request, urllib.parse
def api(path, **q):
    url = "https://www.googleapis.com/youtube/v3/" + path + "?" + urllib.parse.urlencode(q)
    return json.load(urllib.request.urlopen(urllib.request.Request(url, headers={"X-Goog-Api-Key": "dummy"}), timeout=60))
Q = {
 "test":["국민체력100 어르신 측정 방법 의자 앉았다 일어서기","노인 체력검사 악력 측정 방법","3m 표적 돌아오기 측정 방법","8자 보행 측정 국민체력100"],
 "falls_up":["넘어졌을 때 일어나는 방법 노인","낙상 후 바닥에서 일어나기 어르신 병원"],
 "injury":["발목 삐었을 때 응급처치 병원","PEACE LOVE 부상 처치"],
 "cpr":["심폐소생술 방법 질병관리청","자동심장충격기 사용법 소방청","하임리히법 2025 등 두드리기"],
 "kids":["어린이 신체활동 지침 하루 60분","손주와 함께하는 운동 할머니"],
 "pain":["운동 중 통증 어디까지 참아도 되나 병원","관절염 운동 해도 되나 정형외과"],
}
out = {}
for k, qs in Q.items():
    ids = {}
    for q in qs:
        r = api("search", part="snippet", q=q, type="video", maxResults=12, regionCode="KR", relevanceLanguage="ko")
        for it in r["items"]: ids[it["id"]["videoId"]] = 1
    vs = []
    idl = list(ids)
    for i in range(0, len(idl), 50):
        for x in api("videos", part="snippet,statistics,contentDetails", id=",".join(idl[i:i+50]))["items"]:
            vs.append(dict(id=x["id"], t=x["snippet"]["title"], ch=x["snippet"]["channelTitle"], v=int(x["statistics"].get("viewCount",0)), d=x["contentDetails"]["duration"]))
    out[k] = sorted(vs, key=lambda r:-r["v"])
json.dump(out, open("yt4.json","w"), ensure_ascii=False)
for k, vs in out.items():
    print("\n##", k)
    for r in vs[:22]: print(r["v"], r["d"], r["ch"][:16], "|", r["t"][:55], r["id"])
