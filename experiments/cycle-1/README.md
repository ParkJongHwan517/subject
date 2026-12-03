# 사이클 1: H3 검증 (E1, E3)

가설 H3: 사용자가 기준 바지를 줄자로 5곳 재서 입력하는 수고를 끝까지 감수한다
통과 기준(06 §3): M2 입력 완료율 ≥ 70%, M7 걸린 시간 중앙값 ≤ 10분 / 같은 설문에서 E3(H2) M1 ≥ 60%

## 파일

| 파일 | 내용 |
|---|---|
| [01-invite-message.md](01-invite-message.md) | 친구들한테 보낸 초대 메시지 |
| [02-measurement-guide.md](02-measurement-guide.md) | 바지 재는 법 + [그림](images/measure-guide.png) |
| [03-form-questions.md](03-form-questions.md) | 폼 1(입력), 폼 2(결과 후 설문) 문항 |
| [04-sheet-guide.md](04-sheet-guide.md) | 후보 시트 구성, 후보 확인하는 법 |
| [05-result-message.md](05-result-message.md) | 결과 보낼 때 메시지 틀 |
| [candidates.csv](candidates.csv) | 후보 바지 14개(29CM) 사이즈표, 재고 |
| [compare.py](compare.py) | 응답 CSV로 후보 고르고 지표 계산, results.md 생성 |
| results.md | 결과 요약 (응답 받은 뒤 생성, 이름·연락처 없음) |

## 진행

- 11/30 폼 발송, 12/1 23:59 응답 마감 (1건은 12/3 도착)
- 12/3 집계, 결정 Persevere ([results.md](results.md))
- 결과 전달과 폼 2 설문은 아직 안 함 (이름·연락처 없음)
- 결과 정리는 이 폴더에 추가 (응답 요약, 캡처는 이름·연락처 가림)

응답 원본은 `raw/`에만 두고 올리지 않음. 여기 올리는 건 A, B, C 코드로 바꾼 것만.

## 증빙 캡처 (구글 폼 응답 요약 화면)

![응답 5개 요약](images/form-summary.png)

![기준 바지 치수 응답](images/form-measurements.png)
