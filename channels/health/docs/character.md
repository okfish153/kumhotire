# 채널 캐릭터: 젊은 여성 헬스 트레이너

- 정한 날: 2026-12-09 (사용자 결정)
- 한 줄: **어르신을 공경하는 20대 후반 여성 헬스 트레이너.** 가르치는 사람이 아니라 "옆에서 같이 하는 사람"
- 그림 스타일: **부드러운 3D 가족 애니메이션** (따뜻한 색, 둥근 형태. 특정 회사·작품 그림체를 흉내 내지 않는 독자 캐릭터)
- 만드는 곳: 사용자가 Gemini 또는 Google Flow(이미지)에서 기준 그림을 만든다 → 그 한 장을 Flow '재료(ingredients)'로 고정해 모든 장면에 쓴다
- 이름: 미정. 후보 3개를 KIPRIS(상표)·유튜브 검색으로 확인 후 확정 (아래)

## 성격과 말투 (대본·연기 기준)

| 항목 | 내용 |
|---|---|
| 태도 | 어르신을 **선생님·어머님·아버님**으로 존중. 시범 전후 고개 숙여 인사, 두 손 모아 안내 |
| 말투 | 존댓말, 짧고 또렷하게. "잘하셨어요", "천천히 하셔도 돼요", "무리하지 마세요" |
| 하지 않는 것 | 반말, 재촉, 몸매·나이 평가("이 나이에" 등), 전문가 흉내(진단·처방) |
| 역할 | 운동 시범(B6), 도전 시작 신호(B5), 마무리 인사(B8). 이야기 장면(B2)의 순옥 씨는 따로 |

## 확정 기준 그림 (2026-12-09)
- `assets/character/trainer_sheet_turnaround.png` (정면·4분의 3·옆·뒤). 옷은 **A안 그룹 운동 코치**: 짙은 초록 세운 칼라 짚업 재킷 + 지퍼·주머니·소매 노란 테두리, 칼라 안 흰 상의, 왼쪽 가슴 흰 원형 배지(글자 없음), 한쪽 귀 검정 헤드셋 마이크, 검정 끈 은색 초시계, 검정 슬림 바지, 초록 포인트 흰 운동화, 포니테일
- 초시계는 채널 대표 소품("몇 초 버티셨어요?")
- 아래 '겉모습'은 처음 안이고, 위 그림이 우선한다

## 겉모습 (처음 안)

- 한국인 여성, 20대 후반, 맑고 다정한 얼굴, 부드럽게 웃는 눈
- 검은 머리 **낮게 묶은 포니테일**, 앞머리 살짝
- **긴소매 짚업 트레이닝 재킷: 짙은 초록(#1F6B4F)**, 소매에 가는 **노란 줄(#FFD400)** 한 줄
- 안에 흰 티셔츠, **긴 검정 조거 팬츠**(무릎 선이 보이게 너무 헐렁하지 않게), 흰 운동화
- 로고·글자·장신구 없음. 의사 가운·청진기 없음
- 몸 비율: 보통 성인 비율(약 7등신). 자세가 정확히 보이도록 과장된 큰 머리 금지

## 기준 그림 프롬프트 (Gemini / Flow 이미지, 영어가 더 정확함)

### 1) 기준 그림: 전신 세 방향
```
Character design sheet, soft 3D family animation style, warm and friendly, original character (not imitating any studio).
A Korean woman in her late 20s, a kind fitness trainer who deeply respects older adults.
Gentle smiling eyes, natural light makeup, black hair in a low ponytail with soft bangs.
Outfit: long-sleeve zip-up track jacket in deep green (#1F6B4F) with one thin yellow (#FFD400) stripe on each sleeve, plain white t-shirt, full-length black jogger pants (slim enough to see the knee line), white sneakers.
No logos, no text, no jewelry, no doctor coat, no stethoscope.
Realistic adult proportions, about 7 heads tall.
Three full-body views side by side: front, three-quarter, side. Neutral standing pose, arms relaxed.
Plain cream background (#FFF8E7), soft even studio lighting.
```

### 2) 인사 자세 (공경하는 모습, 썸네일·도입용)
```
Same character as the reference image. She stands facing the viewer and gives a polite Korean bow of about 30 degrees, hands gently folded in front of her, warm smile. Full body, plain cream background, soft 3D family animation style.
```

### 3) 상반신 (설명 장면·썸네일 구석용)
```
Same character as the reference image. Waist-up, facing the viewer, one hand open toward the side as if kindly guiding someone, warm encouraging smile. Plain cream background, soft 3D family animation style.
```

- 고르는 법: 3~4장 뽑아 **얼굴·옷이 가장 단정하고 나이·인상이 맞는 한 장**을 기준으로 고정. 드라이브 `01_캐릭터`에 `trainer_ref_front.png` 등으로 올린다
- 그다음부터는 항상 "Same character as the reference image"로 시작하고 기준 그림을 함께 넣는다

## 이름 후보 (확인 전)

| 후보 | 느낌 |
|---|---|
| 새봄 코치 | 겨울 끝, 다시 시작. 채널 첫 편(겨울)과 어울림 |
| 다온 코치 | "좋은 일이 다 온다" 순우리말 |
| 하나 코치 | "하나, 둘, 셋" 세는 소리와 이어짐 |

- 확인: KIPRIS에서 같은 이름의 건강·영상 분야 상표, 유튜브에서 같은 이름 건강 채널이 있는지 → 사용자 확인 후 확정

## 이야기 속 인물 (따로)
- 순옥 씨(73세, 가상): B2·B7 Flow 장면. 얼굴은 안 보이게(손·뒷모습·소품 위주)로 찍어 일관성 문제를 줄인다

## Gemini 캐릭터 시트 프롬프트 (2026-12-09, 4장 세트)

> 순서대로 같은 대화창에서 넣는다. 1장에서 마음에 드는 그림이 나오면, 2~4장은 그 그림을 첨부한 채로 넣는다. 영어 프롬프트가 더 정확하다. 그림 속 글자는 깨지기 쉬워 모두 "no text"로 둔다.

### 시트 1. 기본 시트 (돌려 보기 + 색)
```
Create a professional character model sheet in a soft 3D family animation style (warm, rounded, friendly; an original design, not imitating any studio).

Character: a Korean woman in her late 20s, a kind and cheerful fitness trainer who deeply respects older adults. Oval face, gentle smiling eyes, natural light makeup, healthy skin tone. Black hair in a neat low ponytail with soft side-swept bangs. Slim but athletic build, realistic adult proportions (about 7 heads tall), not exaggerated.

Outfit (must stay identical in every view): long-sleeve zip-up track jacket in deep forest green (#1F6B4F) with ONE thin yellow (#FFD400) stripe running down each sleeve, jacket zipped to mid-chest; plain white crew-neck t-shirt underneath; full-length black jogger pants, slim enough that the knee line is visible; clean white sneakers with white soles. No logos, no jewelry, no watch, no doctor coat, no stethoscope.

Layout: wide landscape sheet on a plain cream background (#FFF8E7). Five full-body views in a row, same scale, standing on the same baseline, neutral A-pose with arms slightly away from the body: front, three-quarter front, side (profile), three-quarter back, back. Under the row, a small strip of four solid color swatches: deep green, yellow, black, white.

Soft even studio lighting, no shadows on the background, high detail, consistent design across all views. No text, no labels, no watermark.
```

### 시트 2. 표정 (첨부: 시트 1 결과)
```
Using the attached character exactly as designed (same face, hair, and outfit), create an expression sheet in the same soft 3D family animation style. Six head-and-shoulders portraits in a 3x2 grid on a plain cream background (#FFF8E7):
1. warm gentle smile (default),
2. bright encouraging smile with a small nod, as if saying "well done",
3. attentive and caring, listening closely to an older person,
4. focused and calm while demonstrating an exercise,
5. light concern with a soft expression, as if saying "please don't overdo it",
6. polite respectful look with eyes slightly lowered during a bow.
Same lighting in every portrait. No text, no labels.
```

### 시트 3. 동작 (첨부: 시트 1 결과)
```
Using the attached character exactly as designed (same face, hair, and outfit), create a pose sheet in the same soft 3D family animation style on a plain cream background (#FFF8E7). Include a sturdy wooden dining chair without wheels as a prop. Six full-body poses, same scale:
1. polite Korean bow of about 30 degrees, hands folded in front,
2. standing behind the chair, feet together side by side, hands hovering just above the chair back,
3. standing behind the chair in a tandem stance: one foot directly in front of the other, the heel of the front foot touching the toes of the back foot, hands hovering above the chair back (side-angle view so both feet are clearly visible),
4. sitting near the front edge of the chair, feet flat on the floor shoulder-width apart, arms crossed over the chest with hands on the opposite shoulders (side view),
5. halfway standing up from the chair with the chest leaning slightly forward, arms still crossed (side view),
6. waist-up, one open hand gesturing to the side kindly, as if guiding someone.
Feet must stay flat and grounded, correct anatomy, five fingers on each hand. No text, no labels.
```

### 시트 4. 썸네일용 (첨부: 시트 1 결과)
```
Using the attached character exactly as designed, create a single waist-up image in the same soft 3D family animation style: she faces the viewer with a warm, trustworthy smile and points with one hand toward the left side of the frame, as if introducing something important. Solid bright yellow background (#FFD400), crisp clean edges so she can be cut out easily, character placed on the right third of the frame. No text.
```

### 고칠 때 쓰는 한 줄 명령 (같은 대화창에서)
- 옷 색이 바뀌었을 때: `Keep everything the same, but make the jacket deep forest green (#1F6B4F) with only one thin yellow stripe on each sleeve.`
- 너무 어리거나 만화 같을 때: `Keep the same design, but make her look like a woman in her late 20s with realistic adult proportions, about 7 heads tall.`
- 일자로 서기 발이 틀렸을 때: `Fix only the feet: the heel of the front foot must touch the toes of the back foot, both feet on one straight line.`
- 얼굴이 달라졌을 때: `Use exactly the same face as in the first attached image.`

### 고르는 기준
- 얼굴이 다정하고 단정한가(과한 화장·꾸밈 없음), 20대 후반으로 보이는가
- 초록 재킷 + 노란 줄 하나 + 검정 조거 + 흰 운동화가 모든 방향에서 같은가
- 손가락 5개, 발이 바닥에 붙어 있는가
- 정해지면 시트 1을 `trainer_sheet_turnaround.png`, 정면 한 장을 `trainer_ref_front.png`로 드라이브 `01_캐릭터`에 올린다
