# 08. 기술 스택

| 제품 | 버전 | 최종 수정 | 관련 가설 |
|---|---|---|---|
| FIT | 0.1 | 2026-11-25 | 전체 |

선택 원칙: ① 2주 내 첫 사용자 도달 ② 분석 이벤트 심기 쉬움 ③ Feature Flag 가능 ④ 팀이 이미 아는 것 ⑤ 무료/종량제 시작

이미 정해진 것: 저장소 ADR-0001에서 Python FastAPI + Supabase + HTML/CSS/JS로 결정했다. 이 PRD는 그 결정을 바꾸지 않고 **언제부터 쓰는지**만 정한다. MS0~MS1은 코드 없이 가고 MS2부터 적용한다.

## 1. 아키텍처 개요

```mermaid
flowchart LR
  U[사용자 폰] --> FM[구글 폼 MS0~MS1]
  FM --> SH[(구글 시트)]
  SH --> OP[운영자 + compare.py]
  OP --> MSG[메신저로 결과 전달]
  U -.MS2부터.-> FE[HTML/JS 웹 폼]
  FE --> API[FastAPI + compare.py]
  API --> DB[(Supabase Postgres)]
```

## 2. 계층별 스택

| 계층 | 선택 | 선택 근거 (MVP 관점) | 검토한 대안 | 월 비용 (예상) | 리스크 / 전환 조건 |
|---|---|---|---|---|---|
| 프론트엔드 | MS0~MS1 구글 폼, MS2부터 HTML/CSS/JS 웹 폼 | ①④ 폼은 당일 배포되고 HTML/JS는 이미 아는 스택 | Next.js — 쓸 이유 없음(기능이 폼 하나), Softr — 이벤트 제약 | 0원. 구글 폼은 개인 계정으로 결제 없이 만들어 씀(요금 페이지에서 개인 계정 조건 문구는 확인 못 함). GitHub Pages 한도는 아래 S2 | 폼 응답 시각이 부정확하면 웹 폼을 앞당김 |
| 백엔드 / API | MS0~MS1 없음(운영자가 시트에서 수동 계산), MS2부터 FastAPI + `fit/compare.py` | ①④ 비교 로직이 이미 구현·테스트됨(12개 통과). MS1에서는 가치만 보면 됨 | Node/NestJS — 이미 아는 Python이 아님 | 0원. Render 무료 웹 서비스 $0, 월 750 인스턴스 시간, 15분 유휴 시 중지 (S4) | 수동 비교 건당 15분 초과 시 MS2를 앞당김 |
| 데이터 | MS0~MS1 구글 시트(기준 바지 입력, 후보 바지 10~12개 사이즈표, 응답), MS2부터 Supabase Postgres | ② 시트는 즉시, Supabase는 ADR-0001 결정. 스키마(reference_clothes, products, product_sizes) 설계 완료 | Firebase — 집계 쿼리 불리, PocketBase — 커뮤니티 작음 | 0원. Supabase Free $0, 프로젝트당 DB 500MB, 1주 비활성 시 일시정지 (S1) | 1주 안 쓰면 일시정지(S1). 시트 행이 100을 넘거나 동시 입력이 늘면 이전 |
| 인증 | MS0~MS1 없음(사용자 코드 A, B…), MS2부터 Supabase Auth | ⑤ 10명 규모에 가입 절차는 입력 수고만 늘려 H3를 오염시킨다 | 자체 인증 — 시간 낭비, 소셜 로그인 — 개인정보 범위 확대 | 0원. Supabase Free MAU 50,000 (S1) | 웹 폼에서 사용자별 기준 옷 저장이 필요해지면(MS2) |
| 호스팅 / 배포 | MS0~MS1 없음, MS2부터 GitHub Pages(정적) + FastAPI 무료 호스팅 후보 | ⑤ 무료 티어에서 시작, 저장소는 이미 GitHub | Vercel — 정적+API 가능하나 Python 서버리스 제약 확인 필요 | 0원. GitHub Pages 사이트 1GB, 월 대역폭 100GB(소프트) (S2). Render 무료는 S4 | GitHub Pages는 상업 목적 사이트 사용을 제한한다(S2). 어필리에이트를 붙이면 호스팅을 옮겨야 함. Render 무료는 첫 요청이 느림(재기동 약 1분) |
| 분석 · 실험 | 구글 시트 수동 기록 (이벤트 이름은 05와 동일) | ② 사용자 10명 안팎에 분석 도구는 과함. 이벤트 이름만 맞춰 두면 나중에 옮기기 쉽다 | PostHog — 이벤트·Feature Flag 한 도구지만 설치 비용 | 0원. 시트 수동 기록. 도입 시 PostHog Free 월 100만 이벤트 (S5) | 사용자 50명 초과 또는 시트 집계에 하루 30분 초과 시 도입 |
| CI/CD | GitHub Actions (기존 ci.yml, pipeline.yml, 이 저장소의 validate-prd.yml) | ④ 이미 쓰고 있다. PRD 검증도 같은 곳에서 돈다 | 로컬 스크립트만 — 재현성 낮음 | 0원. 공개 저장소의 표준 러너는 무료, 비공개 저장소는 플랜 포함 한도 안에서 (S3) | 분당 한도 초과 시 캐시·변경 파일 감지로 줄임(이미 적용) |

### 요금·한도 출처 (공식 페이지, 2026-12-03 확인)

- S1 Supabase: Free $0, DB 500MB, MAU 50,000, 무료 활성 프로젝트 2개, 1주 비활성 시 일시정지. https://supabase.com/pricing
- S2 GitHub Pages: 사이트 1GB, 소프트 대역폭 100GB/월, 상업 목적 사용 제한. https://docs.github.com/en/pages/getting-started-with-github-pages/github-pages-limits
- S3 GitHub Actions: 공개 저장소 표준 러너 무료, 비공개는 플랜 포함 한도. https://docs.github.com/en/billing/concepts/product-billing/github-actions
- S4 Render: 무료 웹 서비스 $0, 512MB, 750시간/월, 15분 유휴 시 중지, 무료 Postgres는 30일 만료. https://render.com/pricing , https://render.com/docs/free
- S5 PostHog: Free $0, 제품 분석 월 100만 이벤트. https://posthog.com/pricing
- S6 Vercel (대안): Hobby $0, 사용량 상한 초과 구매 불가. https://vercel.com/pricing
- S7 Firebase (대안): Spark 무료, Firestore 저장 1GiB, 읽기 5만/일. https://firebase.google.com/pricing

요금은 바뀔 수 있으므로 MS2에서 실제로 쓰기 전에 다시 확인한다. 구글 폼·시트의 개인 계정 무료 조건은 요금 페이지에서 문구를 확인하지 못했다.

### ADR-1: MS0~MS1은 코드 없이 구글 폼과 시트로 간다
- 상황: 상품 실측 데이터를 공식 API로 얻기 어렵고(도매꾹 API는 실측 미제공), 사용자 쪽 입력 수고(H3)가 가장 위험한 가설이다.
- 결정: ADR-0001의 FastAPI + Supabase는 MS2부터 쓴다. MS0~MS1은 폼·시트·수동 비교로 H3와 H1만 본다.
- 결과: 백엔드 개발 일정이 MS2로 밀린다. 대신 첫 사용자까지 걸리는 시간이 며칠로 줄어든다.
- 되돌릴 조건: 수동 비교가 건당 15분을 넘거나, 사용자가 20명을 넘어 운영자 처리가 24시간 회신을 못 지킬 때.

## 3. 분석 · 실험 · Feature Flag

- 이벤트 수집: 구글 시트 — `04-requirements.md` §3 이벤트 표 기준, 열 이름을 이벤트 이름과 똑같이 둔다
- Feature Flag: 쓰지 않는다. 사용자가 10명이라 노출 비율을 조절할 이유가 없다. 50명 초과 시 도입 검토
- 일일 지표 수집: 수동. 자동화(GitHub Actions `metrics.yml`)는 사용자 50명 초과 시 도입
- 코호트: 첫 결과를 받은 날 기준 14일 재요청 여부

## 4. 지금 하지 않을 것

| 하지 않을 것 | 다시 검토할 조건 |
|---|---|
| 상품 이미지 사이즈표 OCR 자동 추출 | M3 ≥ 70% 확인 후, 수동 입력이 건당 15분을 넘을 때 |
| 도매꾹·Cafe24·29CM 등 외부 상품 API/제휴 연동 | 가치(H1) 확인 후, 판매자 API 접근이 실제로 열릴 때 |
| 자연어 조건 검색 ("더 와이드, 검정, 7만원 이하") | 상품 데이터 50건 이상이 쌓였을 때 |
| 로그인·회원가입 | 웹 폼(MS2)에서 기준 옷 저장이 필요해질 때 |
| 네이티브 앱 | 웹 폼 M4 재요청률이 40% 이상으로 유지될 때 |
