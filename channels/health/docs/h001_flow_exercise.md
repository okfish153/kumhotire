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
- **주의 (2026-12-09 첫 시험에서 배움):** 네 방향 시트를 넣으면 Flow가 그 그림을 **첫 장면으로 써서 네 명이 한꺼번에 움직인다.** 시트는 넣지 않는다
- 넣는 그림: **한 사람만 있는 그림** `trainer_ref_front.png`(정면) / 옆면 장면(F4~F6)은 `trainer_ref_side.png`도 함께
- **추천 방법 (2단계):** ① Gemini로 그 장면의 **첫 장면 그림**(거실·의자·자세 시작 모습, 가로 16:9)을 먼저 만든다 → ② Flow **'프레임 → 동영상(Frames to Video)'** 에 그 그림을 첫 프레임으로 넣고 아래 움직임 프롬프트를 붙인다
- 다른 방법: Flow **'재료 → 동영상(Ingredients to Video)'** 에 한 사람 그림만 넣는다
- Flow 화면 비율은 **가로(16:9)** 로 바꾸고 만든다 (첫 시험은 세로로 나왔음)

### ① 첫 장면 그림 프롬프트 (Gemini, 한 사람 그림 첨부)
- F1~F3 공통:
```
Using the attached woman exactly as she is (same face, hair, headset, green jacket with yellow piping, stopwatch, black pants, white sneakers), create ONE single image, wide landscape 16:9. Only one person. She stands behind a sturdy wooden dining chair without wheels whose back is against a plain cream wall, in a bright Korean apartment living room with a light wooden floor. She faces the viewer, standing tall with feet together, hands hovering just above the top of the chair back. Camera at waist height, slightly to the side so both feet are clearly visible, her whole body in frame with space around her. Soft 3D family animation style, soft daylight. No text.
```
- F4~F6 공통 (옆면):
```
Using the attached woman exactly as she is (same face, hair, headset, green jacket with yellow piping, stopwatch, black pants, white sneakers), create ONE single image, wide landscape 16:9. Only one person. Side profile view: she sits near the front edge of a sturdy wooden dining chair without wheels placed against a plain cream wall, in a bright Korean apartment living room with a light wooden floor, feet flat on the floor shoulder-width apart, back straight, hands resting on the front edge of the seat. Camera at waist height, whole body and chair in frame. Soft 3D family animation style, soft daylight. No text.
```
- F0·F7 (정면, 의자 옆에 선 모습):
```
Using the attached woman exactly as she is, create ONE single image, wide landscape 16:9. Only one person. She stands beside a sturdy wooden dining chair without wheels against a plain cream wall in a bright Korean apartment living room, facing the viewer with hands folded in front and a warm smile. Camera at waist height, whole body in frame. Soft 3D family animation style, soft daylight. No text.
```

### ② 움직임 프롬프트 (Flow)
- 프롬프트는 **[공통 앞부분] + [장면] + [피할 것]** 세 덩어리를 이어 붙인다. 초 단위로 움직임을 적어야 Flow가 천천히, 정확히 움직인다

### 공통 앞부분 (매 장면 맨 앞)
```
Only ONE person appears in the whole video: the woman from the attached reference image, a Korean woman fitness coach in her late 20s, dark brown hair in a ponytail, slim black headset microphone over one ear, deep forest green stand-collar zip jacket with thin yellow piping on the zipper, pockets and cuffs, white top at the collar, small round blank white badge on the left chest, silver stopwatch on a black lanyard, slim black training pants, white sneakers with green accents. Same face and outfit in every frame.
Soft 3D family animation style, warm and gentle. Setting: bright Korean apartment living room, plain cream wall, light wooden floor, a sturdy wooden dining chair without wheels standing with its back against the wall. Soft daylight, no harsh shadows.
Camera: locked-off tripod shot at waist height, no camera movement, no zoom, no cuts. Her whole body including both feet is always fully in frame.
Movement: slow, calm, controlled, realistic body mechanics; feet stay planted on the floor unless the action says otherwise.
```

### 피할 것 (매 장면 맨 끝)
```
Avoid: more than one person, multiple copies of her, character sheet or turnaround layout, split screen, camera shake, zooming, scene cuts, extra people, text or captions, logos, changes to her face or clothing colors, extra or missing fingers, feet sliding or floating, the chair moving or having wheels, fast or bouncy movement, the stopwatch swinging wildly.
```

### F0. 인사 → 도전 시작 (16:9, 8초)
```
Front view. 0-2s: she stands beside the chair facing the camera with hands folded in front and a warm smile. 2-4s: she gives a slow, polite Korean bow of about 30 degrees and straightens up. 4-6s: she lifts the stopwatch from her chest with one hand and gently shows it toward the camera with an encouraging smile, as if saying "I'll time you." 6-8s: she lets the stopwatch rest on her chest again and steps calmly behind the chair, facing the camera.
```

### F1. 사다리 1칸: 두 발 나란히 (8초 → 이어 만들기로 10초 이상)
```
Front view. She stands behind the chair facing the camera, feet together side by side with the insides of both feet touching, standing tall. Both hands hover about five centimeters above the top of the chair back, palms down, not touching it, ready to grab it. 0-1s: she settles into the pose. 1-8s: she holds the pose still and steady, breathing calmly, with only tiny natural balance adjustments in the ankles; her feet never move. Calm, focused expression.
```

### F2. 사다리 2칸: 반 일자 (8초 → 10초 이상)
```
Camera about 30 degrees to the side of front so both feet are clearly visible. She stands behind the chair. 0-2s: she slowly slides one foot half a step forward and places it so the inner side of the front foot touches the big toe of the back foot (semi-tandem stance). 2-8s: she holds the pose steadily with tiny natural sways, hands hovering just above the chair back without touching it; her feet never move after placing them.
```

### F3. 사다리 3칸: 일자로 서기 (8초 → 10초 이상, 오늘의 도전)
```
Camera about 30 degrees to the side of front so both feet are clearly visible. She stands behind the chair. 0-2s: she slowly places one foot directly in front of the other on one straight line, the heel of the front foot touching the toes of the back foot (tandem stance). 2-8s: she holds the pose with small natural balance sways, arms slightly out for balance just above the chair back, not touching it, eyes open looking forward; her feet never move after placing them. Calm, focused, slightly proud expression.
```

### F3-발. 일자로 서기 발 클로즈업 (8초)
```
Close-up from a high front-side angle showing only her lower legs and white sneakers on the light wooden floor. 0-3s: the feet are side by side. 3-5s: one foot moves slowly forward and lands directly in front of the other so the heel of the front foot touches the toes of the back foot, both on one straight line. 5-8s: the feet stay completely still in that tandem stance.
```

### F4. 의자 앉았다 일어나기: 두 손 짚고 (옆면, 8초)
```
Side profile view, the chair seen from the side. 0-1s: she sits near the front edge of the chair, back straight, feet flat on the floor about shoulder-width apart and slightly behind her knees, both hands on the front edge of the seat beside her hips. 1-4s: she leans her chest slightly forward, pushes gently with both hands and rises slowly to a full upright standing position, knees in line with her toes. 4-5s: she pauses standing tall. 5-8s: she bends at the hips and knees and lowers herself back down slowly and gently, hips first, touching the seat softly without dropping.
```

### F5. 한 손만 짚고 (옆면, 8초)
```
Side profile view. Same starting position, but only one hand rests on the front edge of the seat; the other hand rests lightly on her thigh. 1-4s: she leans slightly forward and rises slowly to full standing with light support from one hand, knees in line with her toes. 4-5s: she pauses standing tall. 5-8s: she sits back down slowly and gently, hips first, without dropping.
```

### F6. 손 없이: 두 팔 엇갈려 모으기 (옆면, 8초)
```
Side profile view. 0-1s: she sits near the front edge of the chair, feet flat on the floor shoulder-width apart, arms crossed over her chest with each hand on the opposite shoulder, holding the stopwatch still against her chest. 1-4s: she leans her chest slightly forward and stands up slowly to a full upright position without using her hands, knees in line with her toes. 4-5s: she pauses standing tall. 5-8s: she lowers herself back down slowly and gently, hips first, arms still crossed.
```

### F7. 마무리 칭찬 (정면, 8초, B8용)
```
Front view, she stands beside the chair. 0-3s: she smiles warmly at the camera and gives a small encouraging nod with a gentle thumbs-up held at chest height. 3-6s: she brings her hands together in front of her and gives a slow, polite Korean bow of about 30 degrees. 6-8s: she straightens up and keeps a warm, grateful smile.
```

### 쇼츠(9:16)로 만들 때
- 같은 프롬프트에서 `Camera:` 줄 뒤에 `Vertical 9:16 framing, her full body centered with space above her head and below her feet.`를 붙인다
- 쇼츠는 F3(일자로 서기), F2→F3 사다리, F4→F6(손 줄이기) 세 편

### 길이: 8초 시험 → 15초 본편 (2026-12-09)
- Flow는 한 번에 8~15초를 만들 수 있다. **같은 시작 그림으로 8초 시험판을 먼저 만들어 자세를 점검하고, 통과하면 15초 본편을 새로 만든다** (이어 붙이기 아님)
- 길이가 바뀌면 프롬프트의 시간표를 그 길이에 맞게 다시 쓴다. 시간표가 8초인데 15초로 만들면 동작이 늘어지거나 엉뚱한 동작이 끼어든다
- 15초 시간표 원칙: 0~3초 자세 잡기 → 3~13초 **10초 버티기**(CDC 기준을 화면에서 그대로 보여 줌, 중간에 작은 디테일 1~2개: 숨 고르기, 시선, 미소) → 13~15초 마무리(발 모으기, 미소)
- 15초는 길어서 얼굴·옷이 바뀌기 쉽다. 첫 줄과 Avoid에 "same face and outfit in every frame", "no new actions"를 꼭 넣는다

## 자세 점검표 (Claude가 장면마다 확인 → 통과/다시)

| 장면 | 꼭 맞아야 하는 것 (근거) | 흔한 AI 오류 |
|---|---|---|
| 공통 | 같은 얼굴·옷(초록 세운 칼라 재킷·노란 테두리·헤드셋·초시계·흰 배지·검정 바지·흰 운동화), 손가락 5개, 발이 바닥에서 미끄러지지 않음, 의자에 바퀴 없음·벽에 붙음 | 얼굴 바뀜, 옷 색 바뀜, 손가락 수, 발이 둥둥 뜸 |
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
