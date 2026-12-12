import json, urllib.request, urllib.parse, sys, time
def api(path, **q):
    url = "https://www.googleapis.com/youtube/v3/" + path + "?" + urllib.parse.urlencode(q)
    req = urllib.request.Request(url, headers={"X-Goog-Api-Key": "dummy"})
    return json.load(urllib.request.urlopen(req, timeout=60))
kws = ["노인 건강", "시니어 건강 습관", "60대 건강", "70대 건강", "노년 건강 정보", "어르신 운동",
       "노인 근력 운동", "치매 예방", "노인 낙상 예방", "장수 비결", "중장년 건강", "노후 건강 관리",
       "60세 이후 건강", "부모님 건강", "시니어 운동 따라하기", "노인 수면"]
ch = {}
for k in kws:
    for order in ["viewCount", "relevance"]:
        r = api("search", part="snippet", q=k, type="video", maxResults=50, order=order,
                regionCode="KR", relevanceLanguage="ko", videoDuration="long")
        for it in r.get("items", []):
            c = it["snippet"]["channelId"]; ch.setdefault(c, {"title": it["snippet"]["channelTitle"], "hits": 0})
            ch[c]["hits"] += 1
    print(k, len(ch), file=sys.stderr)
json.dump(ch, open(sys.argv[1], "w"), ensure_ascii=False)
