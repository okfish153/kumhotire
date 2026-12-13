import json, urllib.request, urllib.parse
def api(path, **q):
    url = "https://www.googleapis.com/youtube/v3/" + path + "?" + urllib.parse.urlencode(q)
    return json.load(urllib.request.urlopen(urllib.request.Request(url, headers={"X-Goog-Api-Key": "dummy"}), timeout=60))
Q = {
 "toe":["노인 발끝 들기 운동 정강이","앞정강근 운동 낙상 예방 어르신","발목 들기 운동 노인 의자"],
 "knee_ext":["앉아서 무릎 펴기 운동 노인","의자에 앉아서 다리 펴기 무릎 운동 어르신","무릎 관절염 운동 앉아서 다리 들기 병원"],
 "ring":["손가락 고리 테스트 근감소증","종아리 둘레 손가락 근감소증 자가진단"],
 "step2":["2분 제자리 걷기 검사 노인","국민체력100 2분 제자리 걷기"],
 "core":["노인 복식호흡 배꼽 당기기 코어","어르신 코어 운동 의자 호흡"],
 "cool":["노인 정리운동 따라하기","어르신 준비운동 정리운동 보건소"],
 "hipabd":["노인 옆으로 다리 들기 중둔근 의자","어르신 엉덩이 옆 근육 운동 의자 잡고"],
 "wallpush":["노인 벽 밀기 운동","벽 팔굽혀펴기 어르신"],
 "stretch":["노인 스트레칭 반동 주지 않기 정적 스트레칭","어르신 종아리 스트레칭 의자 국민체력100"],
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
json.dump(out, open("yt2.json","w"), ensure_ascii=False)
for k, vs in out.items():
    print("\n##", k)
    for r in vs[:20]: print(r["v"], r["d"], r["ch"][:16], "|", r["t"][:60], r["id"])
