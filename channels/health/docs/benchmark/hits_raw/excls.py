import json, urllib.request, concurrent.futures as cf, collections
D = json.load(open("excm.json"))
P = """아래는 유튜브 운동 영상 '{t}'의 댓글(좋아요 수 포함)입니다. 시청자가 영상을 '잘 보고, 잘 이해하고, 실제로 따라 하는' 데 무엇이 도움이 되었고 무엇이 막혔는지 찾으려 합니다.
각 댓글에 해당하는 코드를 붙이고(없으면 생략), 코드별 개수와 좋아요 합을 세세요.
코드:
보기_좋음(화면·목소리·속도·음악·길이가 편함을 칭찬) / 보기_불편(말 빠름, 글씨 작음, 음악·효과음 거슬림, 너무 김, 광고, 화면 바쁨)
이해_좋음(쉬운 설명, 이유를 알게 됨, 비유, 자세 포인트 짚어줌) / 이해_막힘(동작이 안 보임, 각도 모름, 몇 번인지 모름, 설명 부족)
실천_보고(해 봤다, 결과, 매일 한다, 며칠째) / 실천_의지(내일부터 하겠다, 저장했다) / 실천_장벽(무릎·허리 아파서 못함, 너무 어려움, 시간 없음, 꾸준히 못함, 혼자 못함)
요청(반복 영상, 쉬운 버전, 앉아서 버전, 순서 정리, 시간 표시, 자막, 다음 편)
공감_감정(내 얘기, 감동, 위로, 부모님 생각) / 신뢰(믿음 간다, 근거) / 불신(광고 같다, 틀렸다)
JSON으로만: {{"codes":{{"코드":[개수,좋아요합],...}},"top_help":["가장 많이 칭찬받은 구체적 요소 3개"],"top_block":["가장 많이 막힌 구체적 지점 3개"],"requests":["구체적 요청 3개"]}}
댓글:
{c}"""
def ask(x):
    if not x["cm"]: return x["id"], None
    c = "\n".join(f"- ({l}) " + t.replace("\n"," ") for t, l in x["cm"])
    body = json.dumps({"model":"gemini-3-flash-preview","messages":[{"role":"user","content":P.format(t=x["t"], c=c)}],"response_format":{"type":"json_object"}}).encode()
    for _ in range(3):
        try:
            r = json.load(urllib.request.urlopen(urllib.request.Request("https://generativelanguage.googleapis.com/v1beta/openai/chat/completions", body, {"Authorization":"Bearer dummy","Content-Type":"application/json"}), timeout=300))
            s = r["choices"][0]["message"]["content"]; return x["id"], json.loads(s[s.find("{"):s.rfind("}")+1])
        except Exception: pass
    return x["id"], None
res = {}
with cf.ThreadPoolExecutor(8) as ex:
    for i, o in ex.map(ask, D): res[i] = o
json.dump(res, open("excls.json","w"), ensure_ascii=False)
tot = collections.Counter(); lk = collections.Counter()
for o in res.values():
    if not o: continue
    for k, v in o["codes"].items():
        try: tot[k] += int(v[0]); lk[k] += int(v[1])
        except Exception: pass
s = sum(tot.values())
for k, v in tot.most_common(): print(f"{k:<8} {v:5} {v/s*100:5.1f}%  좋아요 {lk[k]}")
print(sum(1 for o in res.values() if o), "videos")
