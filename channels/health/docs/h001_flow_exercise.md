# H001 Flow 작업 지시서: 운동 따라하기 영상

- 작성: 2026-12-09
- 방식 (사용자 결정): **Flow로 만들고 Claude가 자세를 점검.** 틀리면 다시 만들고, 끝까지 안 되면 그 동작만 나중에 직접 촬영
- 준비물: 캐릭터 기준 그림(`docs/character.md` 1번) — 모든 장면에 **재료(ingredients)로 같은 그림 한 장**을 넣는다
- 근거: 동작·순서·시간은 `docs/h001_fall_evidence.md` F7·F8·F11 (CDC STEADI, CSP·NHS)
- 업로드할 때 유튜브 **'변경되거나 합성된 콘텐츠'** 표시를 켠다

## 공통 설정

- 화면 비율: 롱폼 **16:9**로 먼저 만든다. 쇼츠는 같은 프롬프트로 **9:16**을 따로 만든다(잘라 쓰지 않음)
- 길이: 장면당 8초. 10초가 필요한 동작은 **이어 만들기(extend)** 로 늘리거나, 편집에서 천천히 재생
- 소리: Flow 소리는 끈다(편집에서 우리 목소리·세는 소리를 넣는다)
- 배경(모든 장면 같게): 밝은 한국 아파트 거실, 크림색 벽, 나무 바닥, **바퀴 없는 나무 식탁 의자를 벽에 붙여 둠**, 창은 화면 밖
- 공통 프롬프트 앞부분 (매 장면 맨 앞에 붙임):

```
Same character as the reference image (Korean woman fitness trainer, deep green zip-up track jacket with a thin yellow sleeve stripe, black jogger pants, white sneakers, low ponytail). Soft 3D family animation style. Bright Korean apartment living room with a cream wall and wooden floor. A sturdy wooden dining chair without wheels stands with its back against the wall. Static camera on a tripod at waist height, full body always in frame including feet. Slow, calm, controlled movement. No text, no logos.
```

## 장면 목록

| 번호 | 대본 | 동작 | 카메라 |
|---|---|---|---|
| F0 | 52~53 앞 | 인사: 의자 옆에서 카메라를 보며 30도 고개 숙여 인사 → 의자 등받이 뒤로 가서 섬 | 정면 |
| F1 | 67~68 | 사다리 1칸: 두 발 나란히 붙여 서기, 손은 등받이 바로 위에 띄움 | 정면 |
| F2 | 69~70 | 사다리 2칸: 반 일자 — 한 발 안쪽이 다른 발 엄지발가락에 닿게 | 정면에서 약 30도 비스듬히 |
| F3 | 53~61, 71 | 사다리 3칸: 일자로 서기 — 앞발 뒤꿈치가 뒷발 발끝에 닿게 | 정면에서 약 30도 비스듬히 |
| F3-발 | 56 | 일자로 서기 발 클로즈업 (발 위치 설명용) | 위에서 비스듬히, 발만 |
| F4 | 77~82 | 의자 앉았다 일어나기: 두 손으로 의자 앞쪽 양옆을 짚고 | 옆면 |
| F5 | 83 | 같은 동작, 한 손만 짚고 | 옆면 |
| F6 | 83 | 같은 동작, 두 팔을 가슴 앞에 엇갈려 모으고(손 안 짚음) | 옆면 |

## 장면별 프롬프트 (공통 앞부분 + 아래)

**F0 인사**
```
She stands beside the chair, faces the camera, smiles warmly and gives a polite Korean bow of about 30 degrees with her hands folded in front, then straightens up and steps behind the chair, resting her eyes on the viewer kindly.
```

**F1 두 발 나란히**
```
She stands behind the chair facing the camera, feet together side by side touching each other, standing tall. Her hands hover just above the top of the chair back without touching it, ready to grab it. She holds this still pose calmly, breathing gently, keeping her balance for the whole clip.
```

**F2 반 일자**
```
She stands behind the chair. She places one foot half a step forward so that the inner side of the front foot touches the big toe of the back foot (semi-tandem stance). Her hands hover just above the chair back. She holds the pose steadily for the whole clip with small natural balance adjustments, feet never moving.
```

**F3 일자로 서기**
```
She stands behind the chair. She places one foot directly in front of the other in a straight line, the heel of the front foot touching the toes of the back foot (tandem stance, like standing on a line). Her hands hover just above the chair back. She holds the pose for the whole clip, arms slightly out for balance if needed, feet never moving.
```

**F3-발 클로즈업**
```
Close-up of her feet in white sneakers on the wooden floor, in a tandem stance: the heel of the front foot touching the toes of the back foot, both feet on one straight line. Feet stay still.
```

**F4 두 손 짚고 일어나기**
```
Side view. She sits near the front edge of the chair, feet flat on the floor about shoulder-width apart, back straight. She places both hands on the front edge of the seat beside her hips, leans her chest slightly forward, pushes gently with her hands and stands up slowly to full standing, then sits back down slowly and gently, hips first, without dropping. One full slow repetition.
```

**F5 한 손 짚고**
```
Side view. Same movement as before but she supports herself with only one hand on the front edge of the seat; the other hand rests on her thigh. She stands up slowly to full standing and sits back down slowly, hips first. One full slow repetition.
```

**F6 손 없이 (팔 엇갈려 모으기)**
```
Side view. She sits near the front edge of the chair, feet flat, arms crossed over her chest with hands on opposite shoulders. Leaning slightly forward, she stands up slowly to full standing without using her hands, then sits back down slowly and gently, hips first. One full slow repetition.
```

## 자세 점검표 (Claude가 장면마다 확인 → 통과/다시)

| 장면 | 꼭 맞아야 하는 것 (근거) | 흔한 AI 오류 |
|---|---|---|
| 공통 | 같은 얼굴·옷(초록 재킷·노란 줄·검정 바지·흰 운동화), 손가락 5개, 발이 바닥에서 미끄러지지 않음, 의자에 바퀴 없음·벽에 붙음 | 얼굴 바뀜, 옷 색 바뀜, 손가락 수, 발이 둥둥 뜸 |
| F1 | 두 발이 **붙어** 나란히 (F8) | 발이 벌어짐 |
| F2 | 앞발 **안쪽**이 뒷발 **엄지**에 닿음, 반 발짝만 (F8) | 일자로 서 버림, 발 간격 벌어짐 |
| F3 | 앞발 **뒤꿈치**가 뒷발 **발끝**에 닿고 한 줄 위 (F7·F8), 발이 움직이지 않음 | 발 사이 틈, 옆으로 어긋남, 걸어감 |
| F1~F3 | 손이 등받이 **바로 위**(잡을 수 있는 거리), 의자를 밀거나 기대지 않음, 눈 뜸 | 의자를 꽉 잡음, 의자가 움직임 |
| F4~F6 | 발바닥 전체가 바닥, 무릎이 발끝 방향, **끝까지 일어섬**, 앉을 때 털썩 아님 (F11) | 반만 일어남, 무릎이 안쪽으로 모임, 털썩 앉음, 의자 밀림 |
| F6 | 팔을 가슴 앞에 엇갈려 손이 반대쪽 어깨 (CDC STEADI 30초 의자 검사 자세) | 손으로 무릎·의자 짚음 |

- 통과 못 한 장면은 프롬프트를 고쳐 다시 만든다(최대 3번). 그래도 안 되면 그 동작은 '직접 촬영 목록'으로 넘긴다
- 점검 방법: 사용자가 만든 영상을 드라이브 `H001_겨울낙상/Flow 운동/`에 올리면, Claude가 프레임을 뽑아 위 표로 확인하고 결과를 알려 준다

## 이야기 장면 (같은 방식, 나중에)
- B1 창밖 눈·뉴스 화면, B2 겨울 아침 부엌(순옥 씨 손과 귤 바구니), B2 밤 화장실 문턱에서 수건걸이 잡는 손, B7 달력에 숫자 적는 손 — 얼굴 없이. 지시서는 운동 장면 통과 뒤에 쓴다
