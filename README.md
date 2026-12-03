# FIT: BML 기반 Lean PRD

과제 5 "BML 기반 Lean PRD Skill 구축" 제출 저장소.

소재는 수업 프로젝트로 만들고 있는 **FIT**이다. 내가 이미 잘 맞는 바지(기준 옷)를 기준으로, 사려는 바지의 사이즈별 실측이 기준과 얼마나 다른지 문장으로 알려주는 서비스. 예: "이 M은 내 슬랙스보다 허리 1cm 크고 총장 4cm 짧음"

## 바로가기

| 과제 | 내용 | 위치 |
|---|---|---|
| Part A | Skill 본문 | [.claude/skills/lean-prd/SKILL.md](.claude/skills/lean-prd/SKILL.md) |
| Part A | 도메인 보강한 참고 문서 (변경이력은 파일 맨 위) | [references/mvp-and-milestone-guide.md](.claude/skills/lean-prd/references/mvp-and-milestone-guide.md) Part 3 |
| Part A | 추가한 검증 규칙 4개 (`CUSTOM_RULES`) | [scripts/validate_prd.py](.claude/skills/lean-prd/scripts/validate_prd.py) |
| Part B | Skill로 생성한 PRD 12개 | [docs/prd/](docs/prd/) |
| Part B | 검증 결과 | [docs/prd/VALIDATION.txt](docs/prd/VALIDATION.txt) |
| Part B | 검토 메모 | [docs/prd/11-bml-log.md](docs/prd/11-bml-log.md) 맨 아래 |
| Part B | Skill 호출 흐름 | [docs/skill-session.md](docs/skill-session.md) |
| Part C | 사이클 1 실험 자료 | [experiments/cycle-1/](experiments/cycle-1/) |
| Part D | 회고 | [RETROSPECTIVE.md](RETROSPECTIVE.md) |

## 지금 상태

- PRD 검증 FAIL 0 · WARN 0
- **사이클 1 완료**: 가장 위험한 가설 H3(기준 바지를 줄자로 재서 입력하는 수고를 감수하나) → 받은 6명 중 5명 입력 완료(83%), 중앙값 5분, 결정 Persevere. 마감 안 응답만 보면 67%라 조건부
- 결과 [results.md](experiments/cycle-1/results.md), 기록 [11-bml-log](docs/prd/11-bml-log.md) Cycle 1
- 다음 대상은 H1(차이 문장이 판단에 도움 되나)

## 검증 돌리는 법

```bash
python3 .claude/skills/lean-prd/scripts/validate_prd.py docs/prd
```

`docs/prd/`가 바뀌면 GitHub Actions(`.github/workflows/validate-prd.yml`)에서도 같은 검증이 돈다.

추가한 규칙:

| 규칙 | 잡는 것 |
|---|---|
| `rule_events_match` | 04와 05의 분석 이벤트 이름이 다름 |
| `rule_team_fte` | 07 역할 표의 투입(FTE)에 숫자가 없음 |
| `rule_threshold_consistency` | 05 목표치가 03 성공 기준, 06 판단 기준, 09 종료 조건에서 다르게 적힘 |
| `rule_experiment_per_hypothesis` | 01의 가설 중 06에 실험 블록이 없는 것 |

## 사이클 1 결과 계산

```bash
cd experiments/cycle-1
python3 compare.py raw/form1.csv --invited 8
```

폼 응답 원본은 `experiments/cycle-1/raw/`에만 두고 저장소에는 올리지 않는다. 출력과 제출 자료에는 이름 대신 A, B, C 코드만 쓴다.

## 개인정보

- 이름·연락처는 동의한 사람에게만 받고(결과 전달용), 원본은 비공개 시트에만 있다. 과제 제출이 끝나면 지운다
- 저장소에는 사용자 코드와 치수·응답 내용만 올린다. 키·몸무게는 구간으로만 쓴다
