import json, urllib.request, concurrent.futures as cf, sys
CK = {
"M1":"의자 앉았다 일어나기: 바퀴·팔걸이 없는 의자를 벽에 붙임, 의자 앞쪽에 앉기, 발 어깨너비·발바닥 바닥에, 가슴 펴고 엉덩이부터 살짝 앞으로 숙이기(등 둥글게 말지 않기), 발바닥으로 눌러 일어나며 숨 내쉬기, 끝까지 펴고 서기, 엉덩이 뒤로 빼며 천천히 앉기(털썩 금지), 무릎이 안쪽으로 모이지 않게, 반동 금지. 단계: 두 손 짚기 → 한 손 → 팔 가슴 앞 엇갈려 손 없이. 횟수: 할 수 있는 만큼 → 10번",
"M2":"일자로 서기 사다리(CDC STEADI 4단계 균형 검사 순서): 의자 등받이나 싱크대를 바로 앞에 두고, 눈 뜨고, ① 두 발 나란히 붙여 서기 ② 반 일자(한 발 안쪽을 다른 발 엄지발가락 옆에) ③ 일자(앞발 뒤꿈치가 뒷발 발끝에 닿게) ④ 한 발 서기. 각 10초, 발 떼지 않기, 팔은 벌리거나 몸을 움직여도 됨, 잴 때는 손을 등받이 위에 살짝 띄우기",
"M3":"한 발 서기: 의자 등받이 짚고, 서 있는 무릎 살짝 풀기, 다른 발을 바닥에서 살짝 들기, 몸 기울이지 않기, 눈 감기 금지. 단계: 두 손 → 한 손 → 손가락 → 손 떼기. 10초 목표, 양쪽",
"M4":"발뒤꿈치 들기: 의자 등받이 잡고 바로 서서, 발은 골반너비, 천천히 뒤꿈치를 들어 발끝으로 섰다가 천천히 내려오기, 빨리 튕기지 않기, 몸이 앞으로 쏠리지 않게. 단계: 두 손 → 한 손. 10번",
}
V = [
("M1","CZWDbfpoYF4","국민체력100 JUMP 아카데미 · 의자에 앉았다 일어서기"),
("M1","D7KExoUhSA0","국민체력100 · [어르신기] 30초 의자에 앉았다 일어서기 자가측정법"),
("M1","mz9So3gEgH4","국민체력100_운동처방전 · [무릎 2단계] 의자에 앉았다 일어서기"),
("M1","qkV0UvjXgcs","CDC · 30-Second Chair Stand Test"),
("M1","zf2y6Pvm2Nw","연세간호 건강노화지킴이 · 의자에서 앉았다 일어나기 운동"),
("M1","X_jJDBAkTrM","대한비만학회 운동위원회 · 의자에 앉았다 일어서기"),
("M2","VUq6IgQAVJM","CDC · 4-Stage Balance Test"),
("M2","n5lc_PYZODs","국민체력100 · 양발 나란히 서기(어르신 평형성)"),
("M2","VTFGHFONGgg","국민체력100 · 베개 밟고 서기/교차 서기(어르신 평형성)"),
("M2","Csa1WTJc5ys","국민체력100 · 균형 걷기(어르신 평형성)"),
("M3","TXuY9C4UvI0","국민체력100 · 의자 잡고 서기·한발 들기(어르신 평형성)"),
("M3","aHpzBV7JBOA","국민체력100 · 한발 들기(어르신 평형성)"),
("M3","d0t2St5gTPU","서울시 낙상 예방운동 · 의자잡고 한발로 서기"),
("M3","dSh9vCZIz8A","국민체력100_운동처방전 · [어르신] 의자 잡고 서기 루틴"),
("M4","CTWEDArC3dE","국민체력100 · 덤벨 잡고 뒤꿈치 들기(어르신)"),
("M4","oSMPtC5-hqw","KBS 생로병사의 비밀 · 고령자 종아리 근육 운동법"),
("M4","lhHxwDgOxco","물리치료사 트레이너 · 까치발 들기 올바른 방법"),
("ALL","pCyT7MWC_H4","국민건강보험공단 · 노인 낙상예방 운동 모두 따라하기"),
("ALL","0Hg6Ctkecsk","한국건강증진개발원 · 어르신 근력·균형 운동 완성 프로그램 2주 적응"),
]
P = """당신은 노인운동전문가입니다. 이 영상을 직접 보고, 우리 채널 사용자가 아래 동작을 '촬영 전에 참고'할 수 있게 분석하세요.
우리 기준(점검표): {ck}
답(한국어, 마크다운, 짧게):
1. 영상 정보: 출연자 유형(강사/어르신/애니메이션), 촬영 각도(정면/옆면), 길이 느낌, 자막 유무
2. 이 동작이 나오는 구간: mm:ss~mm:ss 형식으로 모두(여러 동작이면 동작별로)
3. 영상이 보여 주는 자세: 시작 자세 → 움직임 → 끝 자세, 손·발 위치, 속도·횟수
4. 우리 점검표와 같은 점 / 다른 점(다르면 어느 쪽이 더 안전한지 의견)
5. 촬영할 때 따라 할 포인트 2~3개, 피할 점 1~2개
6. 참고 추천도 1~5와 한 줄 이유
소리를 들을 수 없으면 화면 기준이라고 밝히고, 확실하지 않은 것은 '불확실'로 적으세요. 영상이 안 보이면 '영상 확인 불가'라고만 답하세요."""
def ask(v):
    m, vid, name = v
    ck = CK.get(m) or " / ".join(CK.values())
    body = json.dumps({"model":"gemini-3-flash-preview","messages":[{"role":"user","content":[{"type":"text","text":P.format(ck=ck)},{"type":"image_url","image_url":{"url":f"https://www.youtube.com/watch?v={vid}"}}]}]}).encode()
    for _ in range(2):
        try:
            r = json.load(urllib.request.urlopen(urllib.request.Request("https://generativelanguage.googleapis.com/v1beta/openai/chat/completions", body, {"Authorization":"Bearer dummy","Content-Type":"application/json"}), timeout=900))
            return v, r["choices"][0]["message"]["content"]
        except Exception as e: err = str(e)
    return v, "오류: " + err
res = []
with cf.ThreadPoolExecutor(6) as ex:
    for v, a in ex.map(ask, V): res.append(dict(m=v[0], id=v[1], name=v[2], a=a)); print(v[1], len(a), file=sys.stderr)
json.dump(res, open("ana.json","w"), ensure_ascii=False)
