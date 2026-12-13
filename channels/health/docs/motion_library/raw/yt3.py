import json, urllib.request, urllib.parse
def api(path, **q):
    url = "https://www.googleapis.com/youtube/v3/" + path + "?" + urllib.parse.urlencode(q)
    return json.load(urllib.request.urlopen(urllib.request.Request(url, headers={"X-Goog-Api-Key": "dummy"}), timeout=60))
Q = {
 "warm":["어르신 준비운동 따라하기 의자","노인 운동 전 준비운동 관절 돌리기 병원","시니어 동적 스트레칭 준비운동"],
 "cool":["어르신 정리운동 스트레칭 따라하기","운동 후 정리운동 노인 앉아서"],
 "ham":["의자에 앉아서 햄스트링 스트레칭 노인","허벅지 뒤 스트레칭 어르신 의자"],
 "calf":["벽 짚고 종아리 스트레칭 노인","종아리 스트레칭 어르신 병원"],
 "hipflex":["고관절 굴곡근 스트레칭 의자 노인","장요근 스트레칭 어르신 의자"],
 "quad":["허벅지 앞 스트레칭 의자 잡고 노인","대퇴사두근 스트레칭 어르신 국민체력100"],
 "trunk":["앉아서 옆구리 스트레칭 노인","의자 앉아 몸통 비틀기 스트레칭 어르신"],
 "neckshoulder":["목 어깨 스트레칭 어르신 병원","노인 어깨 스트레칭 따라하기 병원"],
 "progress":["의자 앉았다 일어나기 단계별 노인","스쿼트 단계별 어르신 쉬운 것부터","노인 근력운동 단계 높이기"],
 "interval":["인터벌 걷기 노인 빠르게 천천히","시니어 인터벌 걷기 3분","일본식 인터벌 걷기"],
 "talk":["운동 강도 말하기 테스트","노인 운동 강도 숨이 차는 정도"],
 "weight":["노인 체중 감량 근육 지키기 병원","나이 들어 살 빼기 근손실 주의 의사"],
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
json.dump(out, open("yt3.json","w"), ensure_ascii=False)
for k, vs in out.items():
    print("\n##", k)
    for r in vs[:16]: print(r["v"], r["d"], r["ch"][:16], "|", r["t"][:55], r["id"])
