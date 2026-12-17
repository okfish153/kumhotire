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
