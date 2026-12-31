# 휘는 리그와 걷기 동작 (2026-12-31 시작)

시험 영상: `output/hike_walk_loop.mp4` (4.8초 반복 × 3, 1920×1080, 30fps). 스틱 짚고 오르막 걷기.

| 파일 | 하는 일 |
|---|---|
| `trainer_skin.py` | 트레이너 옆모습. 팔·다리·몸통·신발을 그물로 두고 관절에서 부드럽게 휨. 스틱 쥔 손·배낭·눈 깜빡임 |
| `mocap_walk.py` | CMU 07_03 걷기(BVH) → `mocap/cmu/walk_cycle.json` 한 주기 |
| `hike_walk.py` | 걷기 자세(`pose(t)`), 산길 배경, 렌더, 자동 확인(`check`) |

- 준비: `pip install skia-python opencv-python-headless scipy`, `apt-get install -y libegl1 libgles2`
- 확인 `python3 hike_walk.py check` → 렌더 `python3 hike_walk.py render` (4코어 약 50초)
- 다른 동작에 다시 쓰기: 엉덩이·발목·손잡이 자리와 몸통 각도만 정해 `trainer_skin.draw(cv, q)`에 준다. q의 항목은 `hike_walk.base_pose` 참고
- 걸음 바꾸기: `SLOPE`(경사), `T`(한 주기 시간), `D`(보폭), `HIP_DROP`(무릎 굽힘), `LIFT`(발 드는 높이), `POLE`(스틱 길이). 바꾸면 `check`부터
- 실측 그대로인 것: 발 각도·다리 앞뒤 움직임·골반과 어깨 회전의 곡선. 손으로 정한 것: 오르막 경사, 무릎 굽힘, 스틱 잡은 팔, 발 드는 높이. **스틱 자세는 공공 자료와 대조하지 않았으니** 따라 하기 화면에 쓰기 전에 확인한다
- 한계: 옆모습만 됨. 앞모습·돌아서기는 따로 만들어야 함
- 참고 광고(youtube.com/shorts/ZZDwcGb9vFA)는 Gemini가 영상 접근을 거부당해(403) 공개 장면 4장만 분석. 움직임 속도는 확인 안 됨
- CMU 사이트가 안 열릴 때: 같은 자료의 BVH 변환본 github.com/una-dinosauria/cmu-mocap
