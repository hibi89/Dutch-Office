# DutchOffice · 더치오피스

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

저장소를 내려받아 [demo/index.html](demo/index.html)을 브라우저에서 연다. 서버나 가입 없이 인원과 유예 조건을 바꿀 수 있다. 전체 테스트에는 Python 3.11 이상과 GNU g++(C++17)가 필요하다. 마지막 명령은 Node.js 20 이상을 쓴다.

```powershell
python -m pip install -r requirements.txt
python -m unittest discover -s tests
python experiments/simulate.py
node --test tests/demo.test.cjs
```

합성 실험의 수치는 조건에 따른 계산 결과다. 실제 수요와 손익은 아직 확인하지 않았다.
