# DutchOffice · 더치오피스

**[부산에서 야간에만 사무실을 구하는 업체 조사](docs/cycle/NIGHT_DEMAND.md)** · [공개 자료 집계](experiments/cycle/night_demand/). 공간을 찾는 부산 희망 글 6건 중 야간 전용을 명시한 사례는 0건이다. 부산 전체 수요는 미확인이다. 야간 근무를 별도 사무실 임차 의사로 환산하지 않는다.

**[사무실 전체를 매일 주간 한 업체와 야간 한 업체가 쓰는 50대 50 실험](docs/cycle/TWOSHIFT.md)** · [월세 반반 계산기](demo/twoshift.html) · [퇴점 시 손익](experiments/cycle/twoshift/vacancy.csv). 부산 연산동 월세 100만 원 예시는 월세만 각각 50만 원이다. 관리비도 나누고 초기비·추가비·선택 관리료까지 가정하면 업체당 첫해 현금 절감은 528만 원이다. 실제 임대 조건과 수요는 미확인이다.

**[저녁 회의실을 두 회사가 나눠 쓰면](docs/cycle/EVENING.md)** · [한 방 월 손익 계산기](demo/evening.html) · [조건별 첫해 손익](experiments/cycle/evening/presales.csv). 기존 주간 사용자가 비용을 줄이는 구조다. 부산 서면 대관료를 대조하고 실제 수요와 유료 관리 가치가 확인되기 전 신규 임차와 개발 투자를 보류한다.

**[중단한 수익모델 02 · 다지점 본사 월말 검산](docs/cycle/PROFIT.md)** · [첫해 영업 포함 결과](experiments/cycle/profit/small_pool.csv) · [계약 후 비교](experiments/cycle/profit/anchor_stress.csv). 실제 주문과 절감 근거가 확보되기 전 개발비 투입은 보류한다.

**[1월 2일 압축 판단서](docs/cycle/SPRINT.md)** · [모의 영업과 비용 대조표](demo/sprint.html) · [같은 주문에서 확인한 11개 조건](experiments/cycle/sprint/paired.csv). 내릴 수 있는 결정은 무료 검증 범위까지다. 승인과 실적은 미확인이다.

**[2027년 말 검증과 출시 설계](docs/cycle/LAUNCH2027.md)** · [준비비와 채널별 조건](experiments/cycle/plan2027/runway.csv) · [재현 기록](https://github.com/hibi89/Dutch-Office/actions/runs/53113985769). 출시 조건과 가상 실험만 정했다. 현장 검증은 미실행이다.

## [부산 사업모델 01 · 출점과 유료 판매 보류](docs/cycle/DECISION.md)

세입자·임대인·더치오피스가 동시에 이익을 얻을 수 있는지 검토했다. 월 24만 5천 원의 20석을 모두 채워도 세 건물 모두 임대인의 목표에 미달했다. 한 석씩 늘려 비교한 기본 조건에서는 물만골 30석의 간소 구독이 가장 나았다. 구독료를 경로마다 다르게 받을 수 있다고 해도 동시 통과율은 64.74%였다. 실제 수락·입금과 구분한 과거 호가 기반 실험이다.

건물주의 **한 층 전환 판단서**는 무료 검토로 결론이 나면 거기서 끝낸다. 유료 분석의 고객 편익과 원가가 겹치는지 추가 증거가 필요하다. 조사한 건물에는 분석료를 권하지 않는다.

[네 화면 계산기](demo/cycle.html) · [건물주용 한 장 예시](docs/cycle/FIELD.md) · [A~F 비교와 판단 근거](docs/cycle/DECISION.md) · [책임과 거래 검토](docs/cycle/RESPONSIBILITY.md) · [구현과 한계](docs/cycle/SERVICE.md) · [건물별 실행 방법](experiments/cycle/README.md)

## 이전 조사와 가설

**[부산 01 · 7개 생활권 호가와 서면·사상 20석 손익 비교](docs/BUSAN_01.md)**

**[사업화 실행 계획 · P0~P9](docs/ROADMAP.md)** · [부산 시장 조사표](docs/BUSAN_RESEARCH.md)

**[02 · 세입자·임대인·플랫폼 균형 실험](docs/BALANCE.md)** · [검증 데이터](experiments/balance/results/holdout.csv)

[첫 운영 실험 결과 보기](docs/FINDINGS.md) · [재현 방법](docs/METHOD.md) · [Actions 실행](https://github.com/hibi89/Dutch-Office/actions/runs/53011933314)

**초기 가설은 모일수록 월세가 내려간다는 것이다.** 한 층을 여러 독립 사업자가 함께 쓰고, 빈자리가 생겨도 한 달 동안 만실 가격을 유지하는 공동입주 실험이다.

부산에서 컴퓨터 한 대로 일하는 1인 사업자 20곳을 첫 대상으로 가정했다. 건물주와 관리자는 공간을 운영하고 더치오피스는 함께 일할 업체 모집, 구역 배정, 대기자 충원과 월별 정산을 지원한다. 독립 프로젝트이며 실제 입주 모집이나 결제를 시작하지 않았다.

## 월 400만 원 한 층의 예시

|입주 업체|업체당 월세|분담 총액|월세 차액|
|---|---:|---:|---:|
|20|20만|400만|0|
|19, 만실 직후 첫 달|20만|380만|−20만|
|19, 그 다음 달|25만|475만|+75만|
|16|25만|400만|0|
|14|30만|420만|+20만|
|13|30만|390만|−10만|

차액은 공개 적립금으로 관리하는 안이다. 관리비, 이용료, 보증금은 별도다. 만실 할인과 퇴점 유예가 공실 비용을 얼마나 감당하는지 검증한다.

- [사업 구조와 공간 배치](docs/BUSINESS.md) · [요금과 배정 규칙](docs/ENGINE.md)
- [데이터와 API](docs/ARCHITECTURE.md) · [실험 설계](docs/VALIDATION.md) · [4만 경로 결과](experiments/RESULTS.md)
- [요구사항](REQUIREMENTS.md) · [브랜치](docs/BRANCHES.md) · [현황](STATUS.md) · [인계](HANDOFF.md)

## 직접 확인하기

저장소를 내려받아 [demo/cycle.html](demo/cycle.html)을 브라우저에서 연다. 건물 손익, 보고서 사업, 추가 정보의 가치와 검증 근거를 전환할 수 있다. 입력을 전송하지 않는다. 기존 [demo/index.html](demo/index.html)은 위 400만 원 가설을 다룬다. 전체 테스트에는 Python 3.11 이상과 GNU g++(C++17)가 필요하다. 마지막 명령은 Node.js 20 이상을 쓴다.

```powershell
python -m pip install -r requirements.txt
python -m unittest discover -s tests
python experiments/simulate.py
node --test tests/demo.test.cjs tests/cycle.test.cjs
```

합성 실험의 수치는 조건에 따른 계산 결과다. 실제 수요와 손익은 아직 확인하지 않았다.
