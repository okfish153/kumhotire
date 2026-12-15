# 실측 모션 캡처 (CMU Graphics Lab Motion Capture Database)

- 출처: http://mocap.cs.cmu.edu — "The data used in this project was obtained from mocap.cs.cmu.edu. The database was created with funding from NSF EIA-0196217."
- 이용 조건: 누구나 무료로 사용 가능(상업 포함). 원본 데이터 자체를 파는 것만 금지. 영상에는 관절 각도로 바꾼 움직임만 쓰고 원 데이터는 저장소에 넣지 않음.
- 쓴 시도: 일어서기 114_04 "Getting up from chair"(0.0~2.8초), 앉기 113_15 "Sit in chair and get up"(0.6~2.8초). 후보로 받아 본 것: 111_09~11, 114_05·06, 143_18·19, 75_17·19·20.
- 만드는 법: `python3 -I mocap_sts_build.py <ASF·AMC 받은 폴더>` → `sts_rise.json`, `sts_lower.json` (120fps, 리그 각도).
  ASF/AMC → 관절 위치(`mocap_cmu.py`) → 옆모습 각도 → 앉은/선 자세 끝점 보정(엉덩이 높이 진행률로 잇기). 곡선 모양·타이밍은 실측 그대로, 길이만 5초 한 번에 맞춤(일어서기 2.1초, 앉기 2.3초).
- 인증서: 이 사이트는 중간 인증서를 안 보내서 `curl --cacert <프록시 CA + Let's Encrypt YE2>`로 받음(YE2는 github letsencrypt/website 저장소).
- 검수: `critic_strip.py`(초당 6장 프레임 띠 → Gemini 3.1 Pro 채점). 2026-12-15 기록 `critic_strip_*.json`.
