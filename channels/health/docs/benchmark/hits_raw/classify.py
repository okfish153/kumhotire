import json, urllib.request, sys, random, concurrent.futures as cf, re
LAB = ["상식뒤집기","경고금지","공포위급","공감위로","반감논쟁","실용방법","의외호기심","전문가권위","기관연구","숫자목록","나이지목","직접경험실험","돈절약","따라하기운동"]
TOP = ["운동","음식영양","영양제","심뇌혈관","암","치매뇌","당뇨혈당","수면","검진병원","관절통증","소화장","생활습관용품","노화장수","정신마음","기타"]
P = """다음은 한국 유튜브 건강 영상 제목 목록입니다. 각 제목마다 해당하는 '장치' 라벨을 모두 고르고(여러 개 가능), 주제 하나를 고르세요.
장치 라벨 정의:
상식뒤집기: 모두 잘못 알고 있다, 오히려, 사실은 아니다처럼 통념을 뒤집음
경고금지: 하지 마세요, 독이 된다, 최악, 피해야 할
공포위급: 전조증상, 응급실, 죽음, 큰일 난다, 암 같은 두려움 자극
공감위로: 시청자 처지·감정에 공감, 위로, 사연
반감논쟁: 특정 대상(병원, 의사, 제품, 통념 지지자)에 대한 비판이나 의견이 갈릴 만한 도발
실용방법: 하는 법, 방법, 이렇게 하면, 바로 쓸 수 있는 해결책
의외호기심: 생각지 못한 사실, ~하면 일어나는 일, 진짜 이유
전문가권위: 의사, 교수, 명의, 전문의, ○년차 등 사람의 전문성 내세움
기관연구: 연구, 논문, 최신 연구, 대학·기관 이름
숫자목록: 3가지, 5가지, 순위 등 숫자 목록
나이지목: 50대, 60세 이후, 시니어처럼 나이를 지목
직접경험실험: 직접 해 봤다, 후기, 실험, 고백
돈절약: 돈 아끼기, 비용
따라하기운동: 함께 따라 하는 운동 영상
주제: """ + ", ".join(TOP) + """
JSON 배열로만 답하세요: [{"i":번호,"l":["라벨",...],"t":"주제"}, ...]
제목:
"""
def ask(batch):
    txt = P + "\n".join(f"{i}. {t}" for i, t in batch)
    body = json.dumps({"model":"gemini-3-flash-preview","messages":[{"role":"user","content":txt}],"response_format":{"type":"json_object"}}).encode()
    for _ in range(3):
        try:
            r = json.load(urllib.request.urlopen(urllib.request.Request("https://generativelanguage.googleapis.com/v1beta/openai/chat/completions", body, {"Authorization":"Bearer dummy","Content-Type":"application/json"}), timeout=300))
            s = r["choices"][0]["message"]["content"]; s = s[s.find("["):s.rfind("]")+1]
            return json.loads(s)
        except Exception as e: err = e
    print("fail", err, file=sys.stderr); return []
S = json.load(open("split.json"))
random.seed(1)
items = [("h", r) for r in S["hits"]] + [("n", r) for r in random.sample(S["norm"], 800)]
titles = [(i, r["t"]) for i, (_, r) in enumerate(items)]
batches = [titles[k:k+60] for k in range(0, len(titles), 60)]
res = {}
with cf.ThreadPoolExecutor(6) as ex:
    for out in ex.map(ask, batches):
        for o in out:
            try: res[int(o["i"])] = o
            except: pass
rows = []
for i, (g, r) in enumerate(items):
    o = res.get(i)
    if o: rows.append(dict(g=g, **r, labs=o.get("l",[]), topic=o.get("t","")))
json.dump(rows, open("classified.json","w"), ensure_ascii=False)
print(len(rows), "of", len(items))
