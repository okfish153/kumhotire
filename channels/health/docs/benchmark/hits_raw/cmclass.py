import json, urllib.request, concurrent.futures as cf, collections
D = json.load(open("comments.json"))
P = """아래는 유튜브 건강 영상 '{t}'의 댓글입니다. 각 댓글을 하나의 유형으로 분류하세요.
유형: 공감경험(내 얘기다, 나도 그랬다, 사연), 감사도움(도움됐다, 감사, 따라 해 보겠다), 실천보고(해 봤더니 결과), 반박불신(틀렸다, 광고 같다, 의심, 화남), 걱정불안(무섭다, 나도 그런데 어떡하나), 질문, 칭찬출연자(설명 잘한다, 선생님 최고), 기타
그리고 영상 전체 댓글 분위기를 한 줄로 요약하고, 시청자가 가장 크게 반응한 지점(어떤 말·정보에 반응했는지)을 한 줄로 쓰세요.
JSON으로만: {{"counts":{{"유형":개수,...}},"mood":"...","trigger":"..."}}
댓글:
{c}"""
def ask(r):
    cs = D["cm"].get(r["id"], [])
    if not cs: return r["id"], None
    body = json.dumps({"model":"gemini-3-flash-preview","messages":[{"role":"user","content":P.format(t=r["t"], c="\n".join("- "+c.replace("\n"," ") for c in cs))}],"response_format":{"type":"json_object"}}).encode()
    for _ in range(3):
        try:
            x = json.load(urllib.request.urlopen(urllib.request.Request("https://generativelanguage.googleapis.com/v1beta/openai/chat/completions", body, {"Authorization":"Bearer dummy","Content-Type":"application/json"}), timeout=300))
            s = x["choices"][0]["message"]["content"]; return r["id"], json.loads(s[s.find("{"):s.rfind("}")+1])
        except Exception: pass
    return r["id"], None
res = {}
with cf.ThreadPoolExecutor(8) as ex:
    for i, o in ex.map(ask, D["H"]+D["N"]): res[i] = o
json.dump(res, open("cmclass.json","w"), ensure_ascii=False)
for g in ("H","N"):
    tot = collections.Counter()
    for r in D[g]:
        o = res.get(r["id"])
        if o: tot.update({k:int(v) for k,v in o["counts"].items()})
    s = sum(tot.values()); print(g, s, {k: round(v/s*100,1) for k,v in tot.most_common()})
for r in D["H"][:45]:
    o = res.get(r["id"])
    if o: print(r["v"], r["t"][:50], "|", o["trigger"][:120])
