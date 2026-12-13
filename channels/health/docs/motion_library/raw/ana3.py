import json, urllib.request, concurrent.futures as cf, sys
V = [
("발끝 들기(앞정강근, toe raise): 의자·싱크대 짚고 서서 또는 앉아서 발뒤꿈치는 바닥에 둔 채 발끝을 천천히 들었다 내리기. 영상 속 다른 근력·균형 동작(의자 일어서기, 뒤꿈치 들기, 일자 서기, 한 발 서기)도 구간을 적을 것","n8s-8KtfgFM","The Chartered Society of Physiotherapy(영국 물리치료사협회) · Strength and balance exercises for older people"),
("발끝 들기(앞정강근): 발뒤꿈치는 바닥에 둔 채 발끝 들기. 다른 발목 강화 동작도 구간을 적을 것","v0Z0r_VCcRI","더서울병원TV · 발목강화운동 4가지 - 전문의가 보여주는 간단 운동법"),
("발끝 들기(앞정강근)나 발목 운동 구간","wuFdkRzxotc","서울대병원tv · 발목이 불편할 때, 따라하세요"),
]
P = """당신은 운동처방전문가이자 노인운동전문가입니다. 이 영상을 직접 보고, 우리 채널 운영자가 아래 개념·동작을 '공부하고 촬영 전에 참고'할 수 있게 분석하세요.
찾는 개념·동작: {ck}
우리 안전 기준: 의자·벽 같은 지지물 옆에서, 반동 없이 천천히(올릴 땐 하나, 내릴 땐 셋), 숨 참지 않기, 통증 나면 멈춤, 눈 감기 금지.
답(한국어, 마크다운, 짧게):
1. 영상 정보: 출연자 유형(의사/강사/어르신/애니메이션), 촬영 각도, 길이 느낌, 자막 유무
2. 찾는 동작이 나오는 구간: mm:ss~mm:ss 형식으로 모두(여러 동작이면 동작별로). 없으면 '해당 동작 없음'
3. 영상이 보여 주는 자세와 설명: 시작 자세 → 움직임 → 끝 자세, 손·발 위치, 속도·횟수·버티는 시간, 화면 자막 속 요점
4. 우리 안전 기준과 같은 점 / 다른 점(다르면 어느 쪽이 더 안전한지 의견)
5. 따라 할 포인트 2~3개, 피할 점 1~2개
6. 참고 추천도 1~5와 한 줄 이유
소리를 들을 수 없으면 화면 기준이라고 밝히고, 확실하지 않은 것은 '불확실'로 적으세요. 영상이 안 보이면 '영상 확인 불가'라고만 답하세요."""
def ask(v):
    ck, vid, name = v
    body = json.dumps({"model":"gemini-3-flash-preview","messages":[{"role":"user","content":[{"type":"text","text":P.format(ck=ck)},{"type":"image_url","image_url":{"url":f"https://www.youtube.com/watch?v={vid}"}}]}]}).encode()
    err=""
    for _ in range(2):
        try:
            r = json.load(urllib.request.urlopen(urllib.request.Request("https://generativelanguage.googleapis.com/v1beta/openai/chat/completions", body, {"Authorization":"Bearer dummy","Content-Type":"application/json"}), timeout=900))
            return v, r["choices"][0]["message"]["content"]
        except Exception as e: err = str(e)
    return v, "오류: " + err
res = []
with cf.ThreadPoolExecutor(6) as ex:
    for v, a in ex.map(ask, V): res.append(dict(ck=v[0], id=v[1], name=v[2], a=a)); print(v[1], len(a), file=sys.stderr, flush=True)
json.dump(res, open("ana3.json","w"), ensure_ascii=False)
with open("ana3_dump.md","w") as f:
    for r in res: f.write(f"\n\n## {r['name']} ({r['id']})\n찾는 것: {r['ck']}\n\n{r['a']}\n")
print("done")
