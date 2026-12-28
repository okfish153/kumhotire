# 채널 규칙: 건강을 읽는 시간

> 이 파일은 「건강을 읽는 시간」 세션에서만 따른다. 공통 규칙은 저장소 루트 `CLAUDE.md`.
> 작업은 **`channels/health/` 안에서만** 한다 (대본 `docs/`, 그림·음성 `assets/`, 결과 `output/`, 코드 `*.py`).
> 「차를 읽는 시간」·「추억을 읽는 시간」의 파일과 드라이브는 고치지 않는다. 예외 두 가지는 읽기만 한다: 중복 확인용 `channels/chueok/content_registry.csv`, 구조 참고용 `long01_genesis.py`.
> 공통 도구(`tools/`, `video.py`, `audio.py`)는 가져다 쓰기만 한다. 고쳐야 하면 `[공통]` 커밋으로 따로 하고 다른 채널 미리보기를 확인한다.

## 1. 채널

- **한 줄:** 50~60대가 믿고 있던 건강 상식을 연구 근거로 뒤집고, 오늘 바로 해 볼 수 있는 돈 안 드는 실천 3가지를 알려 주는 롱폼 중심 채널
- **대상 바꿈 (2026-12-19 사용자):** 처음 원칙을 다시 세운다. 대상은 **50~60대 본인**(아직 활동하는 분, 빠르면 50대부터 참고)이다. 70대 후반~90대나 몸이 약해 활동이 적은 분에게 맞춘 내용(의자 잡고만 하는 동작, 낙상 뒤 대처 위주)은 주인공이 아니라 동작의 '쉬운 판'으로 챙긴다
- **보게 만드는 원칙 (2026-12-19 사용자):** ① 상식·기존 관념을 깬다 ② "아, 이게 진짜 이런 거였어?"(깨달음) 또는 "아, 이렇게 하면 되는구나"(공감·해법)가 먼저 오게 ③ 재미있게 푼다 ④ 가상 인물 이야기는 꼭 필요하지 않다. 알아듣게 풀어 주는 **해설**도 좋다 ⑤ 보고 공감하고 새로 깨닫고 다음 편도 보게
- **차별점 (2026-12-08):** 설명만 하지 않고 **생활체육 따라하기**를 넣는다. 한 편에 **핵심 동작 1~2개만**, 단순하고 쉽게, 놀이처럼(광고 시간·손주 대결·달력 기록). 사용자가 실제로 한 동작을 찍어 캐릭터를 입힌다(모션 캡처, 방식 A). 따라하기는 롱폼 B6에 넣고 동작 하나씩 쇼츠로도 쓴다
- **근육 설명 (2026-12-19 사용자, 모든 운동 편):** 동작마다 **쓰는 근육의 위치를 그림으로 보여 주고 트레이너가 직접 설명**한다. 순서: 근육 위치(그림에 표시) → 그 근육이 하는 일 → 이 동작이 그 근육을 왜 키우는지(근거) → 바른 자세. 그림은 6번 '전문 그림' 규칙대로 한국어 라벨 해부도(`assets/expert/kb1/kb1_a*`, `commons_ko/`)를 쓰고 직접 그리지 않는다. 설명 내용은 지식 베이스 근육표(노인운동 1부·운동처방 1부)에서 가져오고, 근거 카드에 '근육 설명' 표를 둔다
- **강도별 소개 (2026-12-28 사용자, 모든 운동 편):** 따라하기마다 '같이 하기' 앞에 **쉬움·보통·어려움 세 강도를 하나씩 직접 시연**한다(말과 글로만 두지 않음). 같이 하기는 공공 기관 자료의 기본 동작(보통)으로 하고, 쉬움에는 대체 동작(앉아서 하기·벽이나 의자 짚기)을, 어려움에는 지지 줄이기·더 깊게·더 천천히 중 하나를 넣는다. 굽힘 정도처럼 앞에서 안 보이는 것은 **옆모습**으로 보여 준다(H004 게걸음 수업판 예). 끝의 단계 화면은 '강도 올리기' 한 장(3일 연속 편하면 한 칸 위로)
- **참여형 (2026-12-08):** 보고 끝나는 영상이 아니라 **재 보고 → 따라 하고 → 기록하고 → 다시 오는** 영상. 도전 질문, 3단계 해법, 재미 장치, 기록, 숫자 댓글 남기기 (`docs/topic_pipeline.md` 4단계). **댓글 숫자를 모아 다음 편 첫머리에 보여 드린다는 약속은 하지 않는다** (2026-12-17 사용자)
- **채널 원칙 (2026-12-12):** 다섯 기둥 = ① 세 전문 관점(노인운동·운동처방·헬스케어)이 뼈대 ② 의학·연구·기관·기사로 근거 ③ 시청자 중심(잘 보고·잘 이해하고·실천하게, 댓글 분석 근거) ④ 재미(2~3분마다 웃음 하나) ⑤ 화면 형식(따라하기마다 '안전하게·얼마나·습관으로' 세 칸). 기획·대본은 `docs/channel_principles.md`를 따르고 **통합 검토표 29항목**으로 점검한다
- **주 시청자 (2026-12-19 바뀜):** 50~60대 본인(중심 55~69세). 70대 이상은 각 동작의 쉬운 판으로 함께 챙긴다. 근거는 연구 대상 나이가 50~60대에 걸친 것을 먼저 쓰고, 75세 이상만 본 연구는 그 나이를 밝히고 보조로만 쓴다
- **기준 채널:** 「어르신 건강밥상」(@neww-j1t). 성공 요인은 그대로 가져오고 표현·디자인·캐릭터는 새로 만든다 (영상 문장·그림 복제 금지)
- **추억 채널과 구분:** 추억 = 지난 이야기의 재미 / 건강 = 오늘 할 생활 행동. 새 주제는 두 채널 목록을 모두 확인한다
- **말투:** 존댓말, 다정하고 차분하게. 단정 대신 겸손한 표현("연구에서는 ~로 나타났습니다", "~일 가능성이 있습니다")
- **번호:** `H001`부터 (롱폼 `H001`, 그 롱폼의 쇼츠 전용판 `H001-S1`~`S4`)
- **해시태그 마지막:** `#건강을읽는시간`

## 2. 운영 빈도 (첫 4주, 제한 운영)

| 무엇 | 얼마나 | 언제 |
|---|---|---|
| 롱폼 (12~15분) | 주 1편 | 오전 7~9시 또는 오후 7~9시 |
| 쇼츠 전용판 (1분 이내) | 롱폼 1편당 3~4편, 하루 1편 | 롱폼 다음 날부터, '관련 동영상'으로 롱폼 연결 |

- 롱폼을 먼저 올리고 쇼츠는 그 뒤에. 쇼츠는 롱폼 구간을 잘라 쓰지 않고 쇼츠용으로 따로 만든다
- 4주 뒤 조회·시청 지속률·댓글을 보고 늘릴지 정한다 (`docs/lessons.md`에 기록)

## 3. 롱폼 고정 구조 (기준 채널에서 가져온 핵심)

| 블록 | 시간 | 내용 |
|---|---|---|
| B1 훅 | 0:00~0:45 | 통념 뒤집기 한 문장 + "끝까지 보시면 ○○를 알게 됩니다" |
| B2 이야기·해설 | ~3:00 | 시청자 또래의 생활 장면 하나, **또는** 상식이 왜 틀렸는지 알아듣게 풀어 주는 해설 (가상 인물은 꼭 필요하지 않음. 쓰면 가상이라고 밝힘) |
| B3 비유 | ~5:00 | 몸의 원리를 집안 살림·농사 같은 익숙한 것에 빗대 설명 |
| B4 근거 | ~7:30 | 연구·기관 자료 2개 이상. 숫자는 근거 카드와 똑같이 |
| B5 자가 점검 | ~9:30 | "이런 분은 확인해 보세요" 3~5개 + 병원 상담 안내 |
| B6 실천 3가지 | ~12:30 | 돈 안 드는 것, 집에서 되는 것, 오늘부터 되는 것 |
| B7 오늘 할 일 | ~13:30 | 딱 하나만 고르면 이것 |
| B8 정리 | 끝 | 3줄 요약 + 고정 안내 문구 + 숫자 댓글 요청("해 보신 분은 1, 내일부터 하실 분은 2") |

- 중간중간 짧은 참여 장치: "이 숫자를 기억해 두세요", "지금 한번 따라 해 보세요"
- 롱폼은 영상 안 댓글·구독 요청을 **허용**한다 (기준 채널 방식). 쇼츠는 루트 공통 쇼츠 형식을 따른다
- 쇼츠의 퀴즈와 "하나... 둘... 셋!"은 롱폼에 넣지 않는다. 롱폼은 B5 자가 점검이 그 역할을 한다

## 4. 근거 규칙 (의학 지식은 전문가 흉내 대신 근거로)

- **자료 등급:** S = 계통적 고찰·메타분석, 국가 지침(질병관리청·보건복지부·WHO·CDC·NIH) / A = 큰 코호트·무작위 대조 시험(주요 학술지) / B = 대학·공공기관 보도자료(원 논문 확인 후) / C = 언론 기사(단서로만, 근거로 쓰지 않음) / **제외** = 블로그·유튜브·건강식품 광고·출처 없는 카드뉴스
- **두 출처 원칙:** 핵심 주장은 S·A 등급 2개 이상. 하나뿐이면 표현 수위를 낮추고, 엇갈리면 쓰지 않는다
- **철회 확인:** 논문은 Retraction Watch·PubMed에서 철회 여부를 확인한다
- **AI는 해석만:** 숫자는 원문에서 옮기고, 못 찾으면 "확인불가"로 적는다. 숫자가 맞는 항목(나이대·단위·대상)에 붙었는지 다시 본다
- **다루지 않는 것:** 약 이름·복용법, 치료법, 진단, 건강기능식품·특정 제품 추천, 다른 의견을 가진 사람 비난
- **고정 안내 문구 (B8과 설명란):** "이 영상은 일반적인 건강 정보이며 진료를 대신하지 않습니다. 지병이 있거나 약을 드시는 분은 꼭 담당 의사와 상의하세요."
- 근거 카드 양식은 `docs/templates.md`

## 5. 사람 냄새 나는 문장 (AI 말투 지우기)

- 대본 초안 뒤 반드시 '사람 목소리 편집'을 한 번 한다: AI 상투어 삭제("결론적으로", "다양한", "중요합니다", "~해 보세요!" 연발), 감각 장면 추가(손에 쥔 것, 소리, 냄새), 그 나이대가 겪은 생활 디테일, 시청자에게 직접 말 걸기
- 사람다움 점수 8/10 이상일 때만 다음 단계로 (점수 기준은 `docs/templates.md`)

## 6. 화면·썸네일

- **썸네일:** 글자가 화면을 꽉 채우게. 노랑 #FFD400 · 검정 #111111 · 빨강 #E60012, 두꺼운 고딕, 2~3줄, 한 줄 8자 안팎. 캐릭터는 한쪽 구석에 보조로
- 썸네일 문구와 영상 내용이 어긋나면 안 된다 ("20살 젊어진다" 같은 과장 금지, 영상 안에서 그대로 확인되는 말만)
- **영상 본문 색:** 바탕 크림 #FFF8E7 · 짙은 초록 #1F6B4F · 노랑 강조 #FFD400 · 글자 #222222. 큰 자막(시니어 기준 화면 높이의 7% 이상)
- **캐릭터 (2026-12-09):** **어르신을 공경하는 20대 후반 여성 헬스 트레이너**, 부드러운 3D 애니메이션. 짙은 초록 세운 칼라 재킷(노란 테두리)·헤드셋 마이크·초시계(대표 소품)·검정 슬림 바지·흰 운동화. 기준 그림 `assets/character/trainer_sheet_turnaround.png`. 의사 가운·청진기 금지. 기준 그림 한 장을 Flow 재료로 고정해 모든 장면에 쓴다. 이름은 KIPRIS 확인 후 확정. 자세한 것은 `docs/character.md`
- **목소리 (2026-12-12 확정):** 구글 TTS `ko-KR-Chirp3-HD-Gacrux` (Chirp3-HD 후보 8개 블라인드 선택에서 3번). 문장별 합성은 `h001_tts.py` 방식(무음 다듬기, 숫자 세기는 1초 간격 고정)
- **사진:** 루트 공통 규칙대로 라이선스 확인된 실사진만
- **전문 그림 (2026-12-10):** 근육·해부·신경·자세 같은 전문 내용은 **직접 그리지 않는다**. 출처가 분명한 전문 그림(OpenStax 해부생리학 교과서 CC BY, 공공기관 그림 등)을 원본은 그대로 보관하고, 그림 안 영어 라벨에 우리말 이름을 바로 붙인 판(`kb_label_ko.py` → `assets/expert/commons_ko/`)을 쓴다. 출처 줄에 '한국어 라벨 추가(변경)'을 적는다. 영상용 16:9 해설판은 `kb_plates.py`. 저작자·라이선스는 `assets/expert/commons/CREDITS.md`와 화면 아래 띠에 적는다. 직접 만드는 것은 출처 있는 숫자 도표·표·글 카드만(`kb_figures.py`). 공유-동일조건(CC BY-SA) 그림은 고친 판도 같은 조건으로 공개해야 하니 쓰기 전에 확인
- **노인운동전문가 관점 (2026-12-10):** 운동이 들어가는 모든 대본·장면·브리핑은 Claude가 노인운동전문가로서 `docs/expert/senior_exercise_reference.md` 기준으로 피드백한다. 전문가는 의료인이 아니다: 진단·치료·개인 처방은 하지 않고 '병원과 상의'로 연결. 영상에서 자격을 내세우지 않고 자료 출처로 신뢰를 보여 준다
- **운동 시연 (2026-12-09 바뀜):** 구글 Flow로 만들되, **장면마다 Claude가 공공 기관 자료의 자세와 맞는지 점검표로 확인**한다. 틀리면 다시 만들고(최대 3번), 안 되면 그 동작만 직접 촬영(방식 A). 직접 촬영은 차차 늘린다. 장면별 점검표는 `docs/h00N_flow_exercise.md`
- **따라하기 (모션 캡처 방식 A):** 사용자가 갤럭시 S22 울트라로 직접 찍은 동작 → MediaPipe로 관절 추출 → 부위별 2D 캐릭터를 그 각도로 움직임. 원본 영상은 공개하지 않는다. 동작·횟수는 공공 보건 기관 자료로 근거 카드를 만들고, 화면 아래에 안전 문구를 고정한다. 촬영법·캐릭터 조건은 `docs/motion_capture.md`
- **AI 영상(구글 Flow):** 사람처럼 보이는 AI 장면이 들어가면 유튜브 '변경되거나 합성된 콘텐츠' 표시를 켠다

## 7. 위치

| 무엇 | 어디 |
|---|---|
| 인수인계 | `channels/health/HANDOFF.md` |
| 콘텐츠 목록(중복 확인) | `channels/health/content_registry.csv` (+ 추억 목록도 확인) |
| 템플릿 | `channels/health/docs/templates.md` |
| 교훈·체크리스트 | `channels/health/docs/lessons.md` |
| 주제 찾기 | `channels/health/docs/topic_pipeline.md` (출처·계절 달력·근거 찾기·바꾸기·후보 점수) |
| 노인운동 지식 베이스 | `channels/health/docs/expert/` — 본문 1부 `kb_part1_aging_muscle.md`(교안 1~7장: 전문·쉬운 말·비유·근거 보강·채널 활용, 용어 사전, 주제 씨앗), 2부 `kb_part2_sarcopenia_pain_assessment.md`(교안 8~14장: 근감소증·부상과 통증·평가·스트레칭, 표 `assets/expert/kb2/` ← `kb_figures2.py`), 3부 `kb_part3_principles_prescription_nutrition.md`(교안 15~21장: 운동 원칙·처방의 실제 FITT·질환별 운동·영양·응급 3C, 표 `assets/expert/kb3/` ← `kb_figures3.py`) / 부록 `senior_exercise_reference.md`(권장량, 바로잡기, 동작 도서관, **검토표 12항목**) / 그림 `assets/expert/kb1/`(해부도 해설판 `kb1_a*` + 도표·표), 출처 `assets/expert/commons/CREDITS.md`, PDF `output/expert/` · 드라이브: 「지식 베이스 그림_1부」 폴더 1r6b5N17pOYDeprekOLfXSA4UPXwc3dbp, 그 안 「한글 라벨 해부도」 1KK6dTe2ZomGokins1L_s4CF9M_dUzeQc. 1부 PDF는 연결 도구 한도(10MB/요청) 때문에 장 경계에서 둘로 나눠 00_채널 기본에 올림: ①1~4장 1oDJ9-aZgLabBB1rkr-59Jfpx5w_---zc, ②5~7장 14FitdpHYr6BnvgHyWlxRmeY0yJzCUOIG (pypdf로 나눔, 한 파일 7MB 아래). 2부 PDF 1i3dRgF2ZJ2eKHuFnwEuhQeU3NCmOYeda (Body Movements I 넣은 판), 「지식 베이스 그림_2부」 1qQXX75wAdZmTjDWOWy3p0hP6SgXa5jEW (00_채널 기본 안). 3부 PDF 1lYC6tNT6dWuhwcfTnxAJUH7etNVv3g5o (원문 확인판, 2026-12-11), 「지식 베이스 그림_3부」 1kLImYjzQOlIiDXhkNyngHcAgKd1FEDYu |
| 헬스케어지도사 지식 베이스 | `channels/health/docs/expert/` 상세판 3부(노인운동 KB와 같은 다섯 칸 틀, 장마다 '확인 결과' 표 — 교안 숫자 대신 이 표를 씀): 1부 `kb_hc_part1_paradigm_body_data.md`(교안 1~7장: 비의료 건강관리의 선, 생애주기, 해부 기초, 대사증후군, 체성분, 웨어러블, 영양, 표 `assets/expert/hc1/` ← `kb_figures_hc1.py`), 2부 `kb_hc_part2_movement_mind_sleep_safety.md`(8~14장: 스트레칭, 기능성 운동, 폼롤러·밴드, 호흡·명상·감정 코칭, 수면, 생활 기록, 응급·CPR, 표 `hc2/` ← `kb_figures_hc2.py`), 3부 `kb_hc_part3_coaching_content_case.md`(15~20장: 동기면담, 운동 달력, 유전자 검사, 창업, 콘텐츠·의료광고 금지어, 종합 사례, 표 `hc3/` ← `kb_figures_hc3.py`). PDF `output/expert/kb_hc_part*.pdf`, 드라이브 00_채널 기본: 1부 1kqsUeg8m6QqaOLupuPgiTV6B9Ml4azLP · 2부 1BG-oizYPLvI66818_944U_sgCNOwKkz2 · 3부 1o2-36FYyT_1JziBInTE6X-oxlH9u2pzD (2026-12-11, 요약판은 지움) |
| 운동처방전문가 지식 베이스 | `channels/health/docs/expert/` 상세판(같은 틀 + **관련 동작** 칸, 장마다 '확인 결과' 표, 다른 두 KB와 겹치는 곳은 '같은 내용, 다른 관점'으로 따로 풀어 씀): 1부 `kb_rx_part1_terms_anatomy_physiology.md`(교안 1~7장: 운동 처방의 뜻·채널이 할 것과 안 할 것, 용어, 방향·면(촬영 각도 규칙), 뼈대, 근육 20개 표, 근섬유·신장성 수축('올릴 땐 하나, 내릴 땐 셋')·통증·근육통, 신경 적응·근방추(안전띠)·코어·열린/닫힌 사슬(대체 동작 기준표), 동작 도서관에 넘길 표). 원본 교안 드라이브 1nSp1xXIAtUA28uVhf66cMDIzgxPNdhzH(311쪽, 2부 = 8~13장 p126~211, 3부 = 14~20장 p212~311). 2부 `kb_rx_part2_principles_stretching_weight_prescription.md`(교안 8~13장: 훈련 원리 8가지 → 단계 사다리·쉬는 날, 관절 동작 범위·1분 준비/정리 틀, 정적 스트레칭 '20~30초 × 2번'과 FIFA 루틴을 바꾼 **의자 스트레칭 13가지 표**, 체중(감량 속도·제로 음료 두 문장 짝), FITT 노인판·인터벌 걷기(3분/3분), 운동 학습·피드백 → **트레이너 대사 규칙 다섯 가지**), 3부 `kb_rx_part3_senior_youth_injury_emergency_rights.md`(교안 14~20장: 노인 처방 우선순위·외발서기 숫자 바로잡기, **집에서 하는 자가 검사 5종 표**·'넘기는 선' 표, 유소년 → **손주와 함께 놀이판**, 부상·통증 → **통증 신호등**·넘어진 뒤 일어나기(F01 후보), 응급 3C·2025 지침 반영(등 두드리기 먼저)·2024 심정지 통계, 인권 → **채널 존중 규칙 6가지**). PDF `output/expert/kb_rx_part*.pdf`, 드라이브 00_채널 기본: 1부 1anY3KNRP8sCPa21ryBBpX5GO4xcm8r7Q (참고 영상 V1~V8, 18편) · 2부 1hH-sTqAcQ7VNRMDxiEUAkTn94TcQYiuP (참고 영상 W1~W20, 어운완 적응→향상·국민체력100 의자 스트레칭 등 21편) · 3부 1MAKzdJ1xZmobS4KUXDqlrXcnM3UNxWr2 (참고 영상 Y1~Y20: 국민체력100 어르신 측정·넘어진 뒤 일어나기·병원 통증 기준·CPR/AED/기도 막힘). 분석 원본 `docs/motion_library/raw/reference_analysis_rx_part*.md` |
| 무료 강의 DB | `channels/health/docs/expert/nllc/` — 국민평생교육원(nllc-edu.com) 145과정·3,134강 목록(과정·강의 CSV, JSON, 주제별 색인), 채널 관련도 A·B·C와 주제↔강의 지도는 `README.md`. 찾기 `python3 nllc_db.py search 낙상` / `topic 수면`, 새로 받기 `crawl --refresh`. 강의는 교과서·2차 수준 → 숫자는 원문 재확인. 드라이브 시트 99_자료 출처 안 14ZYb42FWLE7FEVXXP8R-Zb5CCiQhjoTEqoHZAEGp5rI |
| 기준 채널 분석 | `channels/health/docs/benchmark/benchmark_2026-12-12.md` (「어르신 건강밥상」 4편: YouTube Data API 숫자·댓글 + Gemini 영상 분석, H001 비교와 2차판 할 일). 드라이브 00_채널 기본 문서 12YWROJDBZZzjtPFQsHqzL6wJrIe3I8gfZaUM85UbKow. 원본 답 `raw_*.md`. 다시 분석할 때는 같은 질문지 `prompt_*.txt` |
| 꾸준한 채널 분석 | `channels/health/docs/benchmark/stable_channels_2026-12-12.md` (시니어 건강 채널 496곳 → 꾸준한 8곳 + 신생 AI 채널 비교. 결론: 꾸준함은 실제 의사 강의형·트레이너 따라하기형에서 나오고, 얼굴 없는 AI 시니어 건강 채널은 대부분 중앙값 천 단위). 드라이브 00_채널 기본 1cghSqzsHwdBIpObbQPXBRvVKO9ho_qDXpXPr7cmkVH4. 코드·원본 답 `stable_raw/` |
| 대박 영상 분석 | `channels/health/docs/benchmark/hits_2026-12-12.md` (건강 채널 47곳에서 채널 보통의 3배 넘게 나온 793편 vs 보통 800편의 제목 장치·주제 비교 + 댓글 4,562개 분류. 결론: 운동은 전문가 권위 4.2배·경고 2.8배·상식 뒤집기 2.3배, '걷기만 하지 마세요' 틀이 1위, 반감은 시청자 편에서 제3자를 향할 때 튐). 드라이브 00_채널 기본 1-7QN7jCm73cU3096rz3R9jkom5HVvLFN9ollIC8NOW8. 원본 `hits_raw/` |
| 채널 원칙 | `channels/health/docs/channel_principles.md` (다섯 기둥, 관점 충돌 순서, 자격 표기, 운동 영상 댓글 8,384개·웃음 댓글 958개 분석 근거, **통합 검토표 29항목**). 드라이브 00_채널 기본 19DhmF1D7Y0P4SVqLvzZ8OgOsceXtWQdsnD5ZM8YtNgY |
| 동작 참고 영상 | `channels/health/docs/motion_library/reference_videos_M001-M004.md` (촬영할 동작 M001~M004별 추천 영상·볼 구간·배울 점·주의, Gemini 분석 원본 `raw/`). 국민체력100(nfa.kspo.or.kr) 어르신 영상 185편 목록 `nfa_senior_videos.csv`. 공공누리 표시 없음 → **보기·공부용만, 화면 사용 금지**. 드라이브 문서 00_채널 기본 1ptFNiL8e9Pd1FgLNxoZXxj3PxHFUy5aVR_z5bJDlV5o, 시트 99_자료 출처 1alZSjlW6NGp0E5gEi7RvmbE80taxJ6l7ii2udfr3RqY |
| 동작 도서관 시트 | 드라이브 00_채널 기본 구글 시트 1adJxCsSzebQM4Pgyd-d531RSxv8MR3SA9L_WO8AqinU (2026-12-13, 탭: 읽는 법·동작 카드 27장·참고 영상 39편·공통 줄). 카드 = M001~M005 핵심 동작, F01 바닥에서 일어나기, W-1 인터벌 걷기, P01·P02 1분 준비·정리, T01~T05 자가 검사, S01~S13 의자 스트레칭. 원본은 `motion_library_sheet.py` → `docs/motion_library/motion_library.xlsx`·`motion_library_cards.csv`. 카드를 고칠 때는 스크립트를 고쳐 다시 만들고 드라이브 시트를 바꾼다(시트 편집 도구가 없으면 새로 올리고 옛 것을 지움). 동작별 근거 카드 `docs/motion_library/evidence_<번호>_<이름>.md` (F01 바닥에서 일어나기 2026-12-13: NHS 안내·Fleming 2008 원문 확인. 드라이브는 노트북 소스 폴더의 [근거_F01] 1dNs-mSCMmOZg-EUEvEAgdxd897N4fuBoVu0SisJf42w, 옛 문서는 2026-12-15 휴지통) |
| 노트북(NotebookLM) | 사용자가 묻고 찾는 열람실(대본·숫자 확정은 저장소에서). 소스 = 드라이브 00_채널 기본 안 「노트북 소스 (구글 문서판)」 폴더 1d4-vkosze1EL1mQ8DqrfAJyKniLy5A2z 의 구글 문서 16개(2026-12-14: [00_읽는 법]·[원칙]·KB 노인운동 1~3부+부록·헬스케어 1~3부·운동처방 1~3부·[동작] 도서관 문서판·근거 H001·H002·F01). `notebook_sources.py` → `output/notebook_sources/`(주석 지움, 그림 → [그림: 설명], 표 안 굵게 지움). 원본을 고치면 다시 만들어 새로 올리고 노트북에서 소스를 바꾼다(드라이브 연결 도구로는 문서 내용 교체가 안 됨). 맞춤 지침 `docs/notebook_instructions.md`(전체판·짧은판) = 드라이브 문서 1KICGMQsTXwJwGJyYeJeIgVNIXGg-iYTIep9eCNlAQuA. 교안 원본·PDF·기준 채널 분석은 넣지 않음, 스튜디오 결과물은 화면에 쓰지 않음 |
| 캐릭터 | `channels/health/docs/character.md` (성격·겉모습·기준 그림 프롬프트·이름 후보) |
| Flow 운동 지시서 | `channels/health/docs/h001_flow_exercise.md` (장면 F0~F6, 프롬프트, 자세 점검표) |
| 모션 캡처 | `channels/health/docs/motion_capture.md` (직접 촬영용. 차차 사용) |
| 해부학 영상검사기 | `channels/health/motion/` (설명 `motion/README.md`): 영상 → MediaPipe 관절 → 해부학 검사·보정(관절 범위 KB 13-1·무릎 방향·뼈 길이·발 미끄러짐·무게중심) → 점수·motion_clean.json·포즈 맵·2D 캐릭터. `reference.py` = 참고 영상 키포즈 정답지(기하 일관성으로 거름)와 비교 + 채널 규칙(내릴 땐 셋·털썩 없이). 실행 `python3 -m motion.check_video 영상.mp4 출력 --ref sts`, 시험 `python3 -m motion.test_anatomy` |
| 드라이브 최상위 | 「건강을 읽는 시간」 1W6E-kgWrfFclJkzp69qbNtHteDEJyKoG |
| 드라이브 하위 | 00_채널 기본 1fGcq4GtkAIEVoQGDH42aPzOs28aeghuO · 01_캐릭터 1714p1B3Tomq8lp6JXbZZ3_eUNWHXjVTh · 03_에피소드 1jnxI2M4ttJG2cMdkRXPayCctgHsxlq9t · 04_완성 영상 모음 1Qs9G6NlOT4leIBvbaiBY-gn1aPvpD5dY · 05_롱폼·블로그 1Yfy9wEgawcJXgQsiobE2jlK8Dpa6J4ds · 99_자료 출처 1abMkabYEKhQwnBvjW6rQ88tCNlWZDKgl |
| 주제 브리핑 | 예약 작업 「[건강] 건강 주간 주제 브리핑」 trig_01JJLJd44AHSY94HKMJs5MNy (매주 토요일 5:17, 휴대폰 푸시. 재료(이슈·계절·다른 채널) + 참여 설계까지 넣은 기획안 3개 + 추천 1개(12/16 이상). 드라이브 도구 없이 저장소·웹 검색만 씀) |
| H001 겨울 낙상 | 03_에피소드/H001_겨울낙상 1hDtrC_GSgINyZSHcwtH29o0YL-YCkuO5 · 촬영 원본(나만 보기) 16dTYK1AeiLkQr_ppkAWby8gx4DVFgCQv · 대본 `docs/h001_fall_script.md` · 1차판 영상 `output/h001_fall_long.mp4`(15:26 = 1차판 + 65번 자리에 일자로 서기 수업판·77번 자리에 의자 수업판 영상, `h001_fall.py`, 음성 `h001_tts.py`. 대본의 〔…영상〕 줄은 `sc_video`가 그 영상을 그대로 넣음) · 업로드 꾸러미 `docs/h001_fall_upload.md`(2026-12-19, H002와 같은 틀: 제목 A/B·설명란·태그·고정 댓글·스튜디오 설정) = 드라이브 문서 1f-fqD8v5DdjZ1WujSj6ofZeXAL11tT3ZYMe2P53BTQI · 자막 `h001_srt.py` → `output/h001_fall_long.srt` = 드라이브 1ZF_RcO58lOMYNYEJrzLbEZ5zU5_FVR_E · 썸네일 A 1GYbVYmaKoMrLso3rFQsJaKtfVSZxTZnA (확정, 2026-12-17 「그냥」·트레이너 넣은 판), B 13yhecZLlBXvo127vg7Evyje-v4YXkhB1. 영상 파일(55MB)은 사용자가 드라이브에 직접 올림(2026-12-17) · **쇼츠 3편 「TV 광고 시간에 하는 운동법」**(`h001_shorts.py` → S1 의자 `output/h001s1_tv_ad_chair.mp4` · S2 일자로 서기 10초 `h001s2_tv_ad_tandem.mp4` · S3 세 칸 순서 `h001s3_tv_ad_ladder.mp4`, 세로·1분 이내, 화면에 번호 없음, 힘이 가장 드는 의자부터 · 각 편 끝에 힘들면 쉬운 쪽으로 바꾸기 안내, 꼬리표 「TV 광고 시간에」 빨간 상자 강조. 업로드 글 `docs/h001_shorts_upload.md` = 드라이브 문서 1I_7lcHug5ZJi2K9LZyH7WuWWUnIp93f5TIuvjn8g_8Q, 영상 S1 1C2KiJp_qRWfbn-4DkqjfbzAViM7rd09i · S2 1_jDohlG0OB_WfdK5ta8hdo9bxaLqOgO5 · S3 1eGugt5HrBjHh7oRCCtI_PYX17ZhbznDj, 썸네일 S1 1OSaXmsnCb7hQWGMXJjn-2j5G3SRRDbT9 · S2 1ImPuRdzAsF0g9AQHh0J-CW5prP1ELtLl · S3 1XRyllU0vbDZhDWAA1C5rFRMU9OXx0GDQ) |
| H001 2차판 운동 동작 | 실측 모션 캡처(CMU mocap.cs.cmu.edu) → `mocap_cmu.py` → `mocap_sts_build.py` → `docs/motion_library/mocap/cmu/sts_*.json` → `trainer_motion.py`(움직임) + `trainer_rig.py`(부위별 2D 리그) → `exercise_scene.py`(30fps·모션 블러). 검수 `docs/motion_library/mocap/critic_strip.py`. 미리보기 `output/h001_sts_mocap_preview.mp4`. **따라하기 수업판** `h001_sts_lesson.py` → `output/h001_sts_lesson.mp4`(준비·첫 시연·단계·같이 5번·주의·세 칸, 정리 `docs/h001_sts_lesson.md`) · 일자로 서기 `h001_tandem_lesson.py` → `output/h001_tandem_lesson.mp4`(건너편 다리·발 돋보기·같이 10초 두 번, 정리 `docs/h001_tandem_lesson.md`). 진행 상태·남은 일은 `HANDOFF.md` 0번 |
| H002 만 보 | 03_에피소드/H002_만보 1f7aIvVPkMw9VDQeyBIFXD_sLaUyZ9_Sg · 촬영 원본 1hWYUBkMynV_AxHBBJZ1U4R2j9cRuIkKm · 대본 v3 `docs/h002_steps_script.md`(2026-12-18 확정) · 근거 `docs/h002_steps_evidence.md`(원문 재확인 2026-12-17) · 수업판 발뒤꿈치 들기 `h002_heel_lesson.py`(발볼에서 휘는 신발) · 한 발 서기 `h002_onefoot_lesson.py` · 음성 `h002_tts.py` → `assets/voice/h002/` · 롱폼 `h002_steps.py` → `output/h002_steps_long.mp4`(15:08, 78·79번 자리에 수업판) · 썸네일 `thumb_h002.py` A 1akPYgiOTOWhSNOjnWQtoPlBbDkfjBvmZ · B 1S6_v60JCeV9xmU7IFDc7thCPHhiNsJPo · 업로드 꾸러미 `docs/h002_steps_upload.md`(제목 A/B·설명란·태그·고정 댓글·스튜디오 설정) = 드라이브 문서 1b7tBjcFdPKZ1xH6VB-5fctipu4UPArTLSlzOqMIdt8o · 자막 `h002_srt.py` → `output/h002_steps_long.srt` = 드라이브 12U2mDVdGEMv_Ru1qe3WNcxISvyhkPOjo · 영상 파일(46MB)·수업판(13MB씩)은 사용자가 드라이브에 직접 올림 · **쇼츠 3편** `h002_shorts.py`(H001 쇼츠 틀 재사용) → S1 발뒤꿈치 들기 다섯 번 `output/h002s1_tv_ad_heel.mp4`(56초) · S2 의자 잡고 한 발 서기 `h002s2_tv_ad_onefoot.mp4`(54초) — 둘 다 「TV 광고 시간에 하는 운동법」 · S3 걸음 수 연구(시리즈 밖, 퀴즈 + 하나 둘 셋) `h002s3_steps_60.mp4`(45초). 업로드 글 `docs/h002_shorts_upload.md` = 드라이브 문서 1ALZzAOqRnU-nbrN7CjcbJ8D-3M9hoxJXMXv1YAFDXYE, 영상 S1 1286-j8x8h_YIJG49cu7MS0nnPe6BFWIG · S2 1kgpho4XRl7TCdUPXopy7QLkFHH0ChNoa (2026-12-19 발 돋보기 넣은 판) · S3 1M89zUtWDkH63tss2iVACqRqYYnDP6j4J (2026-12-19 숫자 카드 판), 썸네일 S1 1X1VY2G3Monfrt0f3ueUMF9B_fABbFMxi · S2 1Yz8ho5rMP9Cc2L4K6jCOxwwzK-qH5FDe · S3 1Gkzktgb3VTYyx95ba_s_e1TUbGzIkEXu |
| H003 계단 | 근거 `docs/h003_stairs_evidence.md`(C1~C10·A1~A7·D1~D5, eutils 원문 확인, 2026-12-19) · 대본 v1 `docs/h003_stairs_script.md`(90문장, 해설형, 근육 그림 설명, 제목 「아파트 관리비에 포함된 운동기구, 계단 한 칸에 스쿼트 한 번」 확정) · **수업판** 미니 스쿼트 `h003_squat_lesson.py` → `output/h003_squat_lesson.mp4`(2분 37초, 정리 `docs/h003_squat_lesson.md`) · 계단 한 칸 오르내리기 `h003_stepup_lesson.py` → `output/h003_stepup_lesson.mp4`(3분 6초, 계단 17cm·경사 난간, 정리 `docs/h003_stepup_lesson.md`). 두 수업판 모두 해부도 칸(OpenStax 1105 한국어 라벨판) + 트레이너 몸 위 노란 빛으로 일하는 근육 표시 · **롱폼** `h003_stairs.py` → `output/h003_stairs_long.mp4`(15:59, 렌더 367초, 71·73번 자리에 수업판, B3는 해부도 해설판 이름표 줄 강조), 음성 `h003_tts.py` → `assets/voice/h003/`(숫자 읽기 표 SAY), 자막 `h003_srt.py` → `output/h003_stairs_long.srt`, 썸네일 `thumb_h003.py` A(확정)·C(A/B 시험 짝, 2026-12-21 사용자 선택: 40대 후반부터 다리 근육 먼저 빠진다·계단으로 지키기), B·D 예비, 업로드 꾸러미 `docs/h003_stairs_upload.md` · 드라이브 03_에피소드/H003_계단 16TxtZIl13MwkMgYUMc2M_R-YdBtrxGUc(업로드 꾸러미 문서 1Fbr2HthtAjEtNgUUKtlObuvXQBnFR4o5fUDUMCsZuZw · 대본 문서 18_oaceY6SjJh5ZbfL4ON3zf72yrVT1_Exc58l52ffU0 · 썸네일 A 1TSZJjRKUojiGa_jagiNy6W0LlOjfdjXV · C 1IMk6aoS_bQvWXWU1ZAuJxg4r2S-prXa7 · 자막 1-ulwPEo5mPiy6yKw573eM-734ajHoYCY). 영상(52MB)·수업판(13·18MB)은 사용자가 직접 올림 · **쇼츠 4편** `h003_shorts.py`(H001 쇼츠 틀 재사용, 2026-12-21) → S1 무릎 퀴즈(오를 때? 내려갈 때? → 107·261·316·346) `output/h003s1_knee_quiz.mp4`(50초) · S2 「TV 광고 시간에 하는 운동법」 의자 잡고 미니 스쿼트 다섯 번(수업판 움직임 + 해부도 조각 + 몸 위 노란 빛) `h003s2_tv_ad_squat.mp4`(58초) · S3 계단 한 칸 = 한 발 스쿼트(퀴즈, 근육 네 곳 OpenStax 1105 확대 조각 + 노란 고리) `h003s3_onefoot_squat.mp4`(53초) · S4 하루 몇 칸이면(퀴즈 50? 500? → 약 50계단 16~23%, 쌀 포대) `h003s4_apt_steps.mp4`(55초), 시리즈 밖 편은 초록 꼬리표. 업로드 글 `docs/h003_shorts_upload.md` = 드라이브 문서 1a-6hhYoL4RvAOmBw9tOEIMM4uEpKvu8ONF48Rjz31Qk, 영상 S1 12laFyxoL02auoJn_QKNZ4p5g1D_srE2f · S2 1X6NU03wvk4g4jcyQJdXxlz3ZlF5abuuT · S3 1A7zgBG695jnYnzGHiIAy3SOU_13o41zI · S4 1bPn6JYgMjiy6AVO6OuZSvgiyXH8Tptv9, 썸네일 S1 1G7W_n9JRhog0yrxXKY4sQ6tQTQxcH63P · S2 1UO-C2YnVuMvddXL4Ht8VTdO7y4GqL6yq · S3 1rGiw37YAHHuHK31fLoN_z7UbXQFaOGrL · S4 1ndTOOMLUU0W7AWu--yqOea-pUR0RwcNF · H004 등산 근거 초안 `docs/h004_hiking_evidence.md` |

## 8. 파일 이름

- 대본·근거: `docs/h001_<주제>_script.md`, 업로드 글: `docs/h001_<주제>_upload.md`, 근거 카드: `docs/h001_<주제>_evidence.md`
- 영상 코드: `h001_<주제>.py` → `output/h001_<주제>_long.mp4`, 쇼츠 `output/h001s1_<주제>.mp4`
- 음성: `assets/voice/h001/line_XX.wav`

## 9. 만드는 순서

0. 주제 찾기 → 근거 찾기 → 우리 형식으로 바꾸기 (`docs/topic_pipeline.md`). 뉴스·계절은 출발점일 뿐 근거가 아니다. 후보 점수 12/16 이상만 진행
1. 콘텐츠 목록(건강·추억)으로 중복 확인 → "중복 없음/있음"만 알림
2. 근거 카드 작성 (S·A 등급 2개 이상) → 확인불가 항목 표시
3. 8블록 대본 → 사람 목소리 편집 → **통합 검토**(`docs/channel_principles.md` 6장 29항목 = 노인운동 12 + 운동처방·헬스케어·근거·시청자·재미·형식, 대본 끝에 표로) → 사용자 확인
4. 장면표: 그림·실사진·Flow 장면(B1·B2·B7 중심)·모션 따라하기(B6) 나누기. Flow 작업 지시서는 Claude가 쓰고 사용자가 Flow에서 만든다. 따라하기는 사용자가 촬영 → Claude가 관절 추출·캐릭터 입히기
5. 음성(확정 목소리, 문장별) → 길이는 ffprobe로 잰다
6. 영상 렌더: 1080p `-profile:v high -level 4.1 -movflags +faststart`, 렌더 시간 기록
7. 썸네일 2종(A/B)
8. 업로드 글(유튜브 롱폼 설명란·챕터 포함) + 쇼츠 업로드 글 5종 → 드라이브, 콘텐츠 목록 한 줄, 커밋 `[건강] …`
