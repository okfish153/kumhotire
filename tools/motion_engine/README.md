# motion_engine — 어떤 영상의 움직임이든 내 캐릭터로 (2D → 3D)

채널과 무관한 **공통 동작 엔진**이다(커밋 `[공통]`). 사람이 움직이는 영상이나 모션캡처를 **표준 3D 동작(motion3d)** 하나로 바꾼다. 그 데이터를 어느 방향에서든 2D 캐릭터로 그리고, BVH로 내보내 3D 캐릭터에 입힌다.

```
영상 ─detect(MediaPipe)─▶ 관절 ─(건강 채널 해부학 검사기 보정)─▶ 카메라 보정·이동 경로·중력·바닥 ─▶ motion3d
CMU 모션캡처 ───────────────────────────────────────────────────────────────────────────────▶ motion3d
motion3d ─project(아무 방향)─▶ 2D 관절 ─▶ 2D 캐릭터 (channels/health/motion/cutout.py, rig.json)
motion3d ─bvh─▶ BVH ─▶ Blender·Unity 3D 캐릭터 (bench/blender_scene.py = 마네킹 렌더)
```

## 실행 (저장소의 `tools` 폴더에서)

```bash
cd tools
python3 -m motion_engine video 영상.mp4 output/엔진/이름 --views front,three_quarter --preview3d
python3 -m motion_engine cmu 02.asf 02_01.amc output/엔진/walk        # 실측 모션캡처 → 표준 3D
python3 -m motion_engine view output/엔진/walk/motion3d.json view.json --view left --render 옆.mp4
python3 -m motion_engine preview3d output/엔진/walk/motion3d.json 3d.mp4  # Blender 마네킹
python3 -m motion_engine.test_engine                                    # 기하 시험
python3 -m motion_engine bench 장면.mp4 정답.m3d.json                     # 정확도 표
```

준비: `pip install mediapipe opencv-python-headless numpy pillow torch`, 3D는 `apt-get install -y blender`(4.0에서 확인). 리눅스 서버는 `libegl1 libgles2`도 필요하다.

## 표준 3D 동작 (motion3d/1)

- 관절 25개(`skeleton.py`): 골반·허리·가슴·목·머리·머리끝·코, 어깨·팔꿈치·손목·손, 엉덩이·무릎·발목·뒤꿈치·발끝 (좌우는 인물 기준)
- 미터 단위, Y가 위, 바닥 높이 0. 처음 카메라 기준으로 x는 오른쪽, z는 카메라 쪽
- 발 닿음(`contacts`)과 출처·카메라 정보(`meta`)를 함께 담는다

## 영상 → 3D에서 하는 일 (`sources.from_mediapipe`)

1. **몸 모양:** 학습 모델(`lift/`, 아래)이 있으면 그것, 없으면 MediaPipe 3D(엉덩이 원점) 또는 검사기가 뼈 길이를 고정한 3D
2. **실제 위치:** 화면 좌표와 3D 모양이 맞도록 카메라 기준 이동량을 프레임마다 선형 최소제곱으로 구한다. 깊이 방향은 0.5초로 다듬는다
3. **카메라 보정**(`camera.py`): 사람을 뺀 배경 특징점을 추적해 팬·틸트·롤·줌을 구하고, 첫 프레임 카메라 기준으로 되돌린다. 카메라가 걸어가며 찍는 평행 이동은 아직 못 다룬다
4. **중력·바닥:** 무릎을 편 프레임의 몸 세로축을 위로 세우고, 발 높이를 0으로 맞춘다

## 3D로 (`bvh.py`)

관절 위치만으로 관절 회전을 만든다. 몸통과 머리는 좌우 축으로, 팔다리는 굽는 면(경첩 축)으로 비틀림까지 정한다. 다 펴져서 굽는 면이 없을 때는 이전 값을 이어받는다. 쉬는 자세는 T자이고, 인물은 +Z를 보며 왼쪽이 +X다. Blender BVH 가져오기 배율은 0.01(cm → m)이다.

## 2D로 (`project.py`)

- **아무 방향 가상 카메라:** 0 = 정면, 35 = 3/4, 90 = 인물 왼쪽, 180 = 뒤
- **제자리 모드:** 1.5m 넘게 이동하면 수평 이동을 자동으로 뺀다
- **원근 줄임 비율(`bone_stretch`):** 카메라 쪽으로 뻗은 팔다리를 2D 그림에서도 짧게 그린다
- **방향·깊이 정보:** 프레임마다 몸이 향한 각도 `facing_deg`(0 = 카메라를 봄, +는 화면 오른쪽), 화면 위 고개 각도 `head_angle`, 뼈마다 카메라 깊이 `bone_depth`를 함께 낸다 → 네 방향 리그가 정면·3/4·옆·뒤 그림을 고르고 그리는 순서를 정함

## 학습형 2D→3D (`lift/`, 2026-12-17)

MediaPipe 3D는 카메라 쪽 앞뒤(깊이) 흔들림을 실제의 1/3 정도로만 잡는다(벤치마크 A: 좌우·위아래 오차 3~4cm, 깊이 12cm). 화면 2D는 정확하므로, **2D 관절 시퀀스(앞뒤 약 2초)를 보고 3D를 정하는 모델**을 직접 학습했다.

- 자료 `lift/data.py`: CMU 모션캡처 658개(155분, 걷기·앉기·스트레칭·운동 등). **시험용 피험자 02·114는 학습에서 뺐다.** CMU는 상업 포함 모든 용도 무료(출처 문구: "The data used in this project was obtained from mocap.cs.cmu.edu. The database was created with funding from NSF EIA-0196217.")
- 학습 `lift/train.py`: 3D를 무작위 카메라(모든 방향, 2.5~7m, 높이 0.4~2m)로 비춰 2D를 만들고, 거울·속도(0.75~1.3배)·소음·튐 증강을 넣는다. 시간 합성곱 110만 변수, CPU 4코어로 30분
- 가중치 `lift/lifter.pt`(2.2MB, fp16). 다시 학습: `python3 -m motion_engine.lift.data <CMU폴더> train.npz` → `python3 -m motion_engine.lift.train train.npz lifter.pt`
- `from_mediapipe(..., lifter=False)`로 끄면 이전 방식(MediaPipe 3D)

벤치마크(Blender 마네킹 렌더 → MediaPipe heavy → 엔진, 정답 = CMU 실측, 카메라 보정 켬):

| 장면 | 방식 | 전체(cm) | 자세(cm) | 경로(cm) | 굽힘(°) | 떨림(배) |
|---|---|---|---|---|---|---|
| A 걷기, 고정 카메라 30° | MediaPipe 3D | 10.58 | 9.21 | 12.18 | 11.95 | 3.55 |
| | **학습 모델** | **6.61** | **5.35** | **3.42** | **9.56** | **1.27** |
| B 걷기, 팬 8°·줌 1.3배 | MediaPipe 3D | 10.93 | 8.86 | 12.43 | 11.54 | 3.26 |
| | **학습 모델** | **8.43** | **5.04** | **4.99** | **9.43** | **1.47** |
| C 의자에서 일어서기, 옆 70° | MediaPipe 3D | 10.94 | 8.18 | 14.58 | 14.61 | 5.80 |
| | 학습 모델 | 14.58 | **5.16** | **11.77** | **13.31** | **1.96** |

- 자세(관절 모양)·떨림은 세 장면 모두 크게 좋아졌다. 검사기 보정을 더하면 떨림이 0.4~0.9배까지 줄지만 자세 오차는 1cm쯤 늘어난다
- **남은 문제 (C):** 앉은 자세에서 넓적다리가 카메라 쪽을 향하면 깊이가 모호해, 앉을 때 몸 전체가 카메라 쪽으로 20cm쯤 당겨지고 몸통 방향이 19° 틀어진다(잡음 없는 2D로도 전체 7~12cm). 시도해서 효과가 없었던 것: 앉기·굽히기 자료 추가(819개, `lifter2`), 엉덩이 깊이 직접 예측 머리(`traj=True`, 코드는 남김), MediaPipe 3D를 뼈 길이로 다듬기(`refine.py`, 기본 꺼짐)
- 다음 후보: MediaPipe 3D(그림을 본 깊이 단서)를 모델 입력으로 함께 넣기, 의자 앉기 장면을 렌더해 MediaPipe 2D 그대로 미세 학습(자료 차이 줄이기), 더 큰 모델·긴 학습

`bench/run.py`는 이제 "학습", "학습+카메라보정", "학습+검사기+카메라보정"도 함께 비교한다.

## 네 방향 캐릭터 리그 자동 생성 (`rigbuild.py`, 2026-12-17)

정면·3/4·옆·뒤가 한 장에 나란히 있는 캐릭터 시트 → 방향별 부위 PNG 10개 + `rig.json` + `views.json`.

```
python3 -m motion_engine.rigbuild ../channels/health/assets/character/trainer_sheet_turnaround.png ../channels/health/assets/character/rig/trainer_views
```

- 바탕 지우기: 크림 바탕·그림자 + 발 띠는 GrabCut과 신발별 볼록 껍질(크림 위 흰 운동화)
- 관절: MediaPipe 사진 모드(heavy). 좌우는 방향별 화면 위치로 고정(뒤모습에서 좌우가 뒤바뀌는 문제)
- 부위 나누기: 팔다리 캡슐 거리장 + 몸통 다각형, 머리는 목선 위 + 이어진 머리카락(포니테일). 옆모습은 팔 캡슐·엉덩이 아래 다리를 무릎 기준으로 나누고 먼 쪽은 가까운 쪽 복사
- 돌릴 때 틈 없게: 관절 원 겹침, 몸통의 팔 자리·어깨·옷깃 아래를 주변 색으로 채움, 부위끼리 3px 겹침, 바탕 쪽만 1px 깎음
- 손은 살색 캡슐, 발목 아래는 자기 발 캡슐 안 + 다리에서 이어진 덩어리만(반대쪽 신발 조각 방지)
- 렌더(`channels/health/motion/cutout.py`의 `RigSet`): `facing_deg`로 가장 가까운 방향 그림을 고르고(8° 여유로 깜빡임 방지) 반대쪽은 좌우 뒤집기. `bone_depth`로 먼 팔다리는 몸통 뒤에 0.8 어둡게
- 남은 작은 흠: 3/4의 가슴 배지 조각, 무릎 이음새, 카메라 쪽으로 앉을 때 짧아진 허벅지, 손가락 끝 점
- 2026-12-17 추가: 방향마다 `mesh.json` + `mesh_body.png`(몸 전체 한 장)·`mesh_arm_*.png`와 부위 라벨 지도를 함께 만든다 → 건강 채널 `motion/mesh_rig.py`가 이어진 메시로 휜다. 원래 그림에 보이던 픽셀은 원래 색 그대로, 팔에 가려졌던 몸통은 몸통 색으로만 채움, 3/4 먼 어깨에 걸친 흰 배지는 재킷 색으로

## 3D 트레이너 (`human3d/`, 2026-12-18)

2D 한 장 그림을 휘는 방식은 가려진 면(겨드랑이·엉덩이 옆)을 만들 수 없어서, 같은 움직임을 **3D 인체**에 입히는 길을 만들었다.
몸은 MakeHuman 기본 인체·뼈대·뼈 무게(자산 라이선스 **CC0**, 코드(AGPL)는 쓰지 않음)를 Blender 4.0(무료)에서 읽어 쓴다.

```
# MakeHuman 자산: git clone --depth 1 https://github.com/makehumancommunity/makehuman (GIT_LFS_SKIP_SMUDGE=1)
MH=.../makehuman/makehuman/data
export PYTHONPATH=~/.cache/motion/py312        # Blender 파이썬(3.12)용 numpy
blender -b -P human3d/build_trainer.py -- $MH trainer_base.blend          # 몸 + 뼈대 163개
blender -b trainer_base.blend -P human3d/dress_trainer.py -- trainer.blend $MH   # 옷·소품
blender -b trainer.blend -P human3d/render_still.py -- still.png          # 정면·3/4·옆·뒤·얼굴 확인
blender -b trainer.blend -P human3d/animate.py -- sts.m3d.json out/ --yaw 35 --chair --report rep.json
```

- `build_trainer.py`: 20대 여성 체형 + 애니메이션 느낌(큰 눈·조금 큰 머리·작은 코)
- `dress_trainer.py`: 몸 표면을 띄운 껍질로 재킷(세운 칼라·V 앞트임 노란 선·소매 띠·지퍼)·흰 티·검정 바지·흰 운동화(발을 감싼 볼록 껍질, 발 뼈에 붙임)·포니테일·눈썹·눈동자·헤드셋·초시계·배지. 옷 아래 몸은 숨겨(마스크) 살이 뚫고 나오지 않음
- `animate.py`: motion3d 관절 → 뼈 방향 맞추기. 몸통은 골반·어깨 좌우선으로 방향 전체(비틀림 포함), 척추 다섯 마디에 나눠 휨, 팔다리는 부모 회전 위 최소 회전. 뼈 길이는 캐릭터 것 그대로(비율 불변), 위치는 다리 길이 비율. 머리는 가슴 대비 회전의 클립 평균을 빼서 고정 치우침 제거. `--report`는 렌더될 뼈에서 무릎·팔꿈치·엉덩이·어깨 각도와 몸통 기울기를 다시 재 원본과 비교
- 렌더: EEVEE, 720×1280 8샘플 한 장 약 3초(CPU)
- 2026-12-18 고침: 크기 비율을 프레임마다 '엉덩이~발목 직선 거리'로 다시 재서 무릎을 굽힐 때마다 몸이 최대 12% 커졌다 작아짐(=걷기 통통 튐) → 넓적다리+정강이 **뼈 길이 중앙값으로 고정**. 원본 바닥 출렁임(모션캡처 오차)은 디딘 발 기준 바닥선을 빼서 보정. 골반 흔들림(걸음 주기 성분) 3.4cm → 0.8cm
- `project.py`: `hip_height` 출력 추가 (2D 리그의 디딘 발 IK용), `ground_line()`·`hip_height_ratio()`

### 3D 그림체·한국인 체형 (2026-12-18)
- `build_trainer.py`: 동양인 0.95 · 마름 45% · 좁은 골반·엉덩이·허벅지, 작은 가슴, V턱·낮은 코·도톰한 볼, 머리 조금 크게
- `toon.py`: 셀 셰이딩(밝은 면 = 브랜드 색 그대로, 따뜻한 그늘 한 단) + 뒤집은 껍데기 외곽선. 빛 세기로 그늘 경계를 자동으로 맞춤(해 세기 E → 흰 면 E/π). 피부는 그늘을 덜 넣음
- `render_still.py`·`animate.py`는 기본이 그림체, `--real`이면 사실적 재질
- `dress_trainer.py`: 목 바로 아래까지 잠근 세운 칼라, 앞트임 경계를 다듬은 뒤 노란 관(지오메트리 노드)으로 지퍼·칼라 테두리, 머리선 매끈하게, 눈썹·속눈썹 선을 피부 겉면에
- `anime_eye.py` + `dress_trainer.py`: 2D처럼 큰 눈은 그림(눈동자·반짝임·굵은 속눈썹)을 얼굴·눈알 겉면에 맞춘 얇은 판으로 붙임, 볼터치도 같은 방식. `toon.py`는 `outline_w` 정점 무게로 코 둘레 외곽선을 뺌

### 2D 그림을 3D 몸에 입히기 (`paint_prep.py` → `paint_bake.py`, 2026-12-18)
2D 조각 리그는 방향이 바뀔 때 그림을 통째로 바꿔야 해서 끊김·깨짐이 원리적으로 남는다. 그래서 움직임·가려짐·방향 전환은 3D 몸이 맡고, 겉모습은 턴어라운드 시트 그림을 그대로 입힌다.

```bash
blender -b trainer.blend -P human3d/paint_prep.py -- trainer_paint.blend paint/ [--head 1.14]
python3 human3d/paint_bake.py <시트.png> <trainer_views 폴더> paint/ [--debug dbg/]
blender -b trainer_paint.blend -P human3d/animate.py -- turn.m3d.json out/ --yaw 0 --follow --paint
```

- `paint_prep.py` (Blender): 팔을 내려 그림과 같은 자세, 머리를 그림체 비율로 키움(`keep_scale`, 애니메이션에서도 유지), 얼굴 앞면을 부드러운 높이면으로(눈구멍·입 틈 메움 → 그림 얼굴이 늘어나 겹치지 않음), 3D 눈알·이 빼기(그림에 있음, 마이크는 3D 그대로), 부품마다 펼침 지도 `paint`, 그 자세의 겉면을 내보내고 재질을 '구운 그림 그대로(발광)'로 바꿈
- `paint_bake.py`: 방향 6개(앞 0°, 3/4 ±40°, 옆 ±90°, 뒤 180°; 반대쪽은 좌우 뒤집기)마다 ① 3D 관절 ↔ 그림 관절 닮은꼴 + 가우스 휨(배율은 고정: 옆모습 관절이 한 줄이라 찌그러짐 방지) ② 3D를 평면색으로 그려 윤곽·부위 경계(피부·초록·검정)까지 광학 흐름으로 맞춤(머리는 끔: 얼굴 비율 그대로) ③ 깊이로 가려짐을 거르고, 가장 정면인 그림 위주로 섞음(머리는 머리 가운데 방향 기준·3/4 그림 안 씀 → 눈·입 겹침 없음). 안 보인 곳은 3D로 가장 가까운 칠한 점 색
- 머리 옆 규칙 (2026-12-18): 그림체는 귀가 앞쪽이고 얼굴이 좁아 옆 그림을 3D 뺨에 칠하면 옆얼굴 윤곽이 겹친 줄로 남음 → 정면에서 35° 바깥 머리·목 옆은 앞얼굴에서 뽑은 고른 피부색(귀 포함, 모양은 3D 음영). 머리카락 껍질은 그림에서 피부인 곳을 투명(알파 자르기)으로, 옆·뒤 머리선은 3D 기준(귀 윗선 위·귀 뒤 = 머리카락, 귀 둘레는 비움). 그림 마이크는 지우고 3D 마이크
- `animate.py --paint`: 외곽선·툰 그늘 없이 그림 색 그대로, `--only 1,45,90`은 확인용 몇 장만
