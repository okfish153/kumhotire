# H001 Flow 프롬프트: 장면별 통째로 복사용 (v2, 2026-12-09)

- **시트(네 명 그림)는 넣지 않는다.** 한 사람 그림 `trainer_ref_front.png`(옆면 장면은 `trainer_ref_side.png`도)만 넣는다 — 드라이브 01_캐릭터
- Flow 화면 비율을 **가로 16:9**로 바꾼다
- 추천: Gemini로 첫 장면 그림을 먼저 만들고(①) → Flow '프레임 → 동영상'에 넣고 ② 프롬프트
- 추천 순서: F3 → F3-발 → F1 → F2 → F4 → F5 → F6 → F0 → F7

## ① 첫 장면 그림 (Gemini, 한 사람 그림 첨부)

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


## ② 움직임 (Flow, 장면마다 상자 하나 통째로)

### F0. 인사 → 도전 시작 (16:9, 8초)
```
Only ONE person appears in the whole video: the woman from the attached reference image, a Korean woman fitness coach in her late 20s, dark brown hair in a ponytail, slim black headset microphone over one ear, deep forest green stand-collar zip jacket with thin yellow piping on the zipper, pockets and cuffs, white top at the collar, small round blank white badge on the left chest, silver stopwatch on a black lanyard, slim black training pants, white sneakers with green accents. Same face and outfit in every frame.
Soft 3D family animation style, warm and gentle. Setting: bright Korean apartment living room, plain cream wall, light wooden floor, a sturdy wooden dining chair without wheels standing with its back against the wall. Soft daylight, no harsh shadows.
Camera: locked-off tripod shot at waist height, no camera movement, no zoom, no cuts. Her whole body including both feet is always fully in frame.
Movement: slow, calm, controlled, realistic body mechanics; feet stay planted on the floor unless the action says otherwise.
Front view. 0-2s: she stands beside the chair facing the camera with hands folded in front and a warm smile. 2-4s: she gives a slow, polite Korean bow of about 30 degrees and straightens up. 4-6s: she lifts the stopwatch from her chest with one hand and gently shows it toward the camera with an encouraging smile, as if saying "I'll time you." 6-8s: she lets the stopwatch rest on her chest again and steps calmly behind the chair, facing the camera.
Avoid: more than one person, multiple copies of her, character sheet or turnaround layout, split screen, camera shake, zooming, scene cuts, extra people, text or captions, logos, changes to her face or clothing colors, extra or missing fingers, feet sliding or floating, the chair moving or having wheels, fast or bouncy movement, the stopwatch swinging wildly.
```

### F1. 사다리 1칸: 두 발 나란히 (8초 → 이어 만들기로 10초 이상)
```
Only ONE person appears in the whole video: the woman from the attached reference image, a Korean woman fitness coach in her late 20s, dark brown hair in a ponytail, slim black headset microphone over one ear, deep forest green stand-collar zip jacket with thin yellow piping on the zipper, pockets and cuffs, white top at the collar, small round blank white badge on the left chest, silver stopwatch on a black lanyard, slim black training pants, white sneakers with green accents. Same face and outfit in every frame.
Soft 3D family animation style, warm and gentle. Setting: bright Korean apartment living room, plain cream wall, light wooden floor, a sturdy wooden dining chair without wheels standing with its back against the wall. Soft daylight, no harsh shadows.
Camera: locked-off tripod shot at waist height, no camera movement, no zoom, no cuts. Her whole body including both feet is always fully in frame.
Movement: slow, calm, controlled, realistic body mechanics; feet stay planted on the floor unless the action says otherwise.
Front view. She stands behind the chair facing the camera, feet together side by side with the insides of both feet touching, standing tall. Both hands hover about five centimeters above the top of the chair back, palms down, not touching it, ready to grab it. 0-1s: she settles into the pose. 1-8s: she holds the pose still and steady, breathing calmly, with only tiny natural balance adjustments in the ankles; her feet never move. Calm, focused expression.
Avoid: more than one person, multiple copies of her, character sheet or turnaround layout, split screen, camera shake, zooming, scene cuts, extra people, text or captions, logos, changes to her face or clothing colors, extra or missing fingers, feet sliding or floating, the chair moving or having wheels, fast or bouncy movement, the stopwatch swinging wildly.
```

### F2. 사다리 2칸: 반 일자 (8초 → 10초 이상)
```
Only ONE person appears in the whole video: the woman from the attached reference image, a Korean woman fitness coach in her late 20s, dark brown hair in a ponytail, slim black headset microphone over one ear, deep forest green stand-collar zip jacket with thin yellow piping on the zipper, pockets and cuffs, white top at the collar, small round blank white badge on the left chest, silver stopwatch on a black lanyard, slim black training pants, white sneakers with green accents. Same face and outfit in every frame.
Soft 3D family animation style, warm and gentle. Setting: bright Korean apartment living room, plain cream wall, light wooden floor, a sturdy wooden dining chair without wheels standing with its back against the wall. Soft daylight, no harsh shadows.
Camera: locked-off tripod shot at waist height, no camera movement, no zoom, no cuts. Her whole body including both feet is always fully in frame.
Movement: slow, calm, controlled, realistic body mechanics; feet stay planted on the floor unless the action says otherwise.
Camera about 30 degrees to the side of front so both feet are clearly visible. She stands behind the chair. 0-2s: she slowly slides one foot half a step forward and places it so the inner side of the front foot touches the big toe of the back foot (semi-tandem stance). 2-8s: she holds the pose steadily with tiny natural sways, hands hovering just above the chair back without touching it; her feet never move after placing them.
Avoid: more than one person, multiple copies of her, character sheet or turnaround layout, split screen, camera shake, zooming, scene cuts, extra people, text or captions, logos, changes to her face or clothing colors, extra or missing fingers, feet sliding or floating, the chair moving or having wheels, fast or bouncy movement, the stopwatch swinging wildly.
```

### F3. 사다리 3칸: 일자로 서기 (8초 → 10초 이상, 오늘의 도전)
```
Only ONE person appears in the whole video: the woman from the attached reference image, a Korean woman fitness coach in her late 20s, dark brown hair in a ponytail, slim black headset microphone over one ear, deep forest green stand-collar zip jacket with thin yellow piping on the zipper, pockets and cuffs, white top at the collar, small round blank white badge on the left chest, silver stopwatch on a black lanyard, slim black training pants, white sneakers with green accents. Same face and outfit in every frame.
Soft 3D family animation style, warm and gentle. Setting: bright Korean apartment living room, plain cream wall, light wooden floor, a sturdy wooden dining chair without wheels standing with its back against the wall. Soft daylight, no harsh shadows.
Camera: locked-off tripod shot at waist height, no camera movement, no zoom, no cuts. Her whole body including both feet is always fully in frame.
Movement: slow, calm, controlled, realistic body mechanics; feet stay planted on the floor unless the action says otherwise.
Camera about 30 degrees to the side of front so both feet are clearly visible. She stands behind the chair. 0-2s: she slowly places one foot directly in front of the other on one straight line, the heel of the front foot touching the toes of the back foot (tandem stance). 2-8s: she holds the pose with small natural balance sways, arms slightly out for balance just above the chair back, not touching it, eyes open looking forward; her feet never move after placing them. Calm, focused, slightly proud expression.
Avoid: more than one person, multiple copies of her, character sheet or turnaround layout, split screen, camera shake, zooming, scene cuts, extra people, text or captions, logos, changes to her face or clothing colors, extra or missing fingers, feet sliding or floating, the chair moving or having wheels, fast or bouncy movement, the stopwatch swinging wildly.
```

### F3-발. 일자로 서기 발 클로즈업 (8초)
```
Only ONE person appears in the whole video: the woman from the attached reference image, a Korean woman fitness coach in her late 20s, dark brown hair in a ponytail, slim black headset microphone over one ear, deep forest green stand-collar zip jacket with thin yellow piping on the zipper, pockets and cuffs, white top at the collar, small round blank white badge on the left chest, silver stopwatch on a black lanyard, slim black training pants, white sneakers with green accents. Same face and outfit in every frame.
Soft 3D family animation style, warm and gentle. Setting: bright Korean apartment living room, plain cream wall, light wooden floor, a sturdy wooden dining chair without wheels standing with its back against the wall. Soft daylight, no harsh shadows.
Camera: locked-off tripod shot at waist height, no camera movement, no zoom, no cuts. Her whole body including both feet is always fully in frame.
Movement: slow, calm, controlled, realistic body mechanics; feet stay planted on the floor unless the action says otherwise.
Close-up from a high front-side angle showing only her lower legs and white sneakers on the light wooden floor. 0-3s: the feet are side by side. 3-5s: one foot moves slowly forward and lands directly in front of the other so the heel of the front foot touches the toes of the back foot, both on one straight line. 5-8s: the feet stay completely still in that tandem stance.
Avoid: more than one person, multiple copies of her, character sheet or turnaround layout, split screen, camera shake, zooming, scene cuts, extra people, text or captions, logos, changes to her face or clothing colors, extra or missing fingers, feet sliding or floating, the chair moving or having wheels, fast or bouncy movement, the stopwatch swinging wildly.
```

### F4. 의자 앉았다 일어나기: 두 손 짚고 (옆면, 8초)
```
Only ONE person appears in the whole video: the woman from the attached reference image, a Korean woman fitness coach in her late 20s, dark brown hair in a ponytail, slim black headset microphone over one ear, deep forest green stand-collar zip jacket with thin yellow piping on the zipper, pockets and cuffs, white top at the collar, small round blank white badge on the left chest, silver stopwatch on a black lanyard, slim black training pants, white sneakers with green accents. Same face and outfit in every frame.
Soft 3D family animation style, warm and gentle. Setting: bright Korean apartment living room, plain cream wall, light wooden floor, a sturdy wooden dining chair without wheels standing with its back against the wall. Soft daylight, no harsh shadows.
Camera: locked-off tripod shot at waist height, no camera movement, no zoom, no cuts. Her whole body including both feet is always fully in frame.
Movement: slow, calm, controlled, realistic body mechanics; feet stay planted on the floor unless the action says otherwise.
Side profile view, the chair seen from the side. 0-1s: she sits near the front edge of the chair, back straight, feet flat on the floor about shoulder-width apart and slightly behind her knees, both hands on the front edge of the seat beside her hips. 1-4s: she leans her chest slightly forward, pushes gently with both hands and rises slowly to a full upright standing position, knees in line with her toes. 4-5s: she pauses standing tall. 5-8s: she bends at the hips and knees and lowers herself back down slowly and gently, hips first, touching the seat softly without dropping.
Avoid: more than one person, multiple copies of her, character sheet or turnaround layout, split screen, camera shake, zooming, scene cuts, extra people, text or captions, logos, changes to her face or clothing colors, extra or missing fingers, feet sliding or floating, the chair moving or having wheels, fast or bouncy movement, the stopwatch swinging wildly.
```

### F5. 한 손만 짚고 (옆면, 8초)
```
Only ONE person appears in the whole video: the woman from the attached reference image, a Korean woman fitness coach in her late 20s, dark brown hair in a ponytail, slim black headset microphone over one ear, deep forest green stand-collar zip jacket with thin yellow piping on the zipper, pockets and cuffs, white top at the collar, small round blank white badge on the left chest, silver stopwatch on a black lanyard, slim black training pants, white sneakers with green accents. Same face and outfit in every frame.
Soft 3D family animation style, warm and gentle. Setting: bright Korean apartment living room, plain cream wall, light wooden floor, a sturdy wooden dining chair without wheels standing with its back against the wall. Soft daylight, no harsh shadows.
Camera: locked-off tripod shot at waist height, no camera movement, no zoom, no cuts. Her whole body including both feet is always fully in frame.
Movement: slow, calm, controlled, realistic body mechanics; feet stay planted on the floor unless the action says otherwise.
Side profile view. Same starting position, but only one hand rests on the front edge of the seat; the other hand rests lightly on her thigh. 1-4s: she leans slightly forward and rises slowly to full standing with light support from one hand, knees in line with her toes. 4-5s: she pauses standing tall. 5-8s: she sits back down slowly and gently, hips first, without dropping.
Avoid: more than one person, multiple copies of her, character sheet or turnaround layout, split screen, camera shake, zooming, scene cuts, extra people, text or captions, logos, changes to her face or clothing colors, extra or missing fingers, feet sliding or floating, the chair moving or having wheels, fast or bouncy movement, the stopwatch swinging wildly.
```

### F6. 손 없이: 두 팔 엇갈려 모으기 (옆면, 8초)
```
Only ONE person appears in the whole video: the woman from the attached reference image, a Korean woman fitness coach in her late 20s, dark brown hair in a ponytail, slim black headset microphone over one ear, deep forest green stand-collar zip jacket with thin yellow piping on the zipper, pockets and cuffs, white top at the collar, small round blank white badge on the left chest, silver stopwatch on a black lanyard, slim black training pants, white sneakers with green accents. Same face and outfit in every frame.
Soft 3D family animation style, warm and gentle. Setting: bright Korean apartment living room, plain cream wall, light wooden floor, a sturdy wooden dining chair without wheels standing with its back against the wall. Soft daylight, no harsh shadows.
Camera: locked-off tripod shot at waist height, no camera movement, no zoom, no cuts. Her whole body including both feet is always fully in frame.
Movement: slow, calm, controlled, realistic body mechanics; feet stay planted on the floor unless the action says otherwise.
Side profile view. 0-1s: she sits near the front edge of the chair, feet flat on the floor shoulder-width apart, arms crossed over her chest with each hand on the opposite shoulder, holding the stopwatch still against her chest. 1-4s: she leans her chest slightly forward and stands up slowly to a full upright position without using her hands, knees in line with her toes. 4-5s: she pauses standing tall. 5-8s: she lowers herself back down slowly and gently, hips first, arms still crossed.
Avoid: more than one person, multiple copies of her, character sheet or turnaround layout, split screen, camera shake, zooming, scene cuts, extra people, text or captions, logos, changes to her face or clothing colors, extra or missing fingers, feet sliding or floating, the chair moving or having wheels, fast or bouncy movement, the stopwatch swinging wildly.
```

### F7. 마무리 칭찬 (정면, 8초, B8용)
```
Only ONE person appears in the whole video: the woman from the attached reference image, a Korean woman fitness coach in her late 20s, dark brown hair in a ponytail, slim black headset microphone over one ear, deep forest green stand-collar zip jacket with thin yellow piping on the zipper, pockets and cuffs, white top at the collar, small round blank white badge on the left chest, silver stopwatch on a black lanyard, slim black training pants, white sneakers with green accents. Same face and outfit in every frame.
Soft 3D family animation style, warm and gentle. Setting: bright Korean apartment living room, plain cream wall, light wooden floor, a sturdy wooden dining chair without wheels standing with its back against the wall. Soft daylight, no harsh shadows.
Camera: locked-off tripod shot at waist height, no camera movement, no zoom, no cuts. Her whole body including both feet is always fully in frame.
Movement: slow, calm, controlled, realistic body mechanics; feet stay planted on the floor unless the action says otherwise.
Front view, she stands beside the chair. 0-3s: she smiles warmly at the camera and gives a small encouraging nod with a gentle thumbs-up held at chest height. 3-6s: she brings her hands together in front of her and gives a slow, polite Korean bow of about 30 degrees. 6-8s: she straightens up and keeps a warm, grateful smile.
Avoid: more than one person, multiple copies of her, character sheet or turnaround layout, split screen, camera shake, zooming, scene cuts, extra people, text or captions, logos, changes to her face or clothing colors, extra or missing fingers, feet sliding or floating, the chair moving or having wheels, fast or bouncy movement, the stopwatch swinging wildly.
```

### 이어 만들기 (F1~F3을 10초 넘게, Extend에 붙여 넣기)
```
She keeps holding exactly the same pose, feet not moving, small natural balance sways, calm breathing. Only one person. Same face, outfit and camera. Avoid: camera movement, feet sliding, changes to her face or clothing, extra people.
```
