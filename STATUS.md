# 더치오피스 현황 · 2027-01-01 KST

## 최신 · [부산 야간 전용 사무실 수요](docs/cycle/NIGHT_DEMAND.md)

research/busan-pilot · 실행 411d7b92464cfc80d9d508429695cc800493c5a9 · [Actions PASS](https://github.com/hibi89/Dutch-Office/actions/runs/53122052013). Python 77개, Node 35개, C++와 기존 실험 재현 통과. checkout@v4와 setup-python@v5에 Node 실행 환경 변경 경고가 있었다. [집계 3개 CSV 12행](experiments/cycle/night_demand/)을 오프라인으로 재현한다. 수작업으로 읽은 공개 자료의 완전성은 검증 대상 밖이다.

공개 구함 글은 부산 6건 중 야간 전용 명시 0건이다. 선별한 업무 시각 8건이 각각 20~06시, 19~07시, 18~08시에 들어오는 경우는 3건, 5건, 7건이다. 부산 전체 임차 희망 업체 수 UNASSESSED. 고객 접촉·계약·결제·배포 NOT_RUN.

## 이전 · [사무실 전체 월세 반반](docs/cycle/TWOSHIFT.md)

research/busan-pilot · 실행 코드 5c21fbea43d5a3b8aecc42fa743a11637549e74b · [Actions PASS](https://github.com/hibi89/Dutch-Office/actions/runs/53119895111). Python 73개, Node 35개, C++ 및 기존 실험 재현. [교대 실험](experiments/cycle/twoshift/) 5개 CSV 167행과 [계산기](demo/twoshift.html) 비교. Actions의 기존 checkout@v4와 setup-python@v5에 실행 환경 변경 경고가 있었다.

동일 사무실을 주간 한 업체와 야간 한 업체가 365일 쓰면 연산동 월세 100만 원 예시의 월세는 각 50만 원이다. 공유 추가비·선택 관리료와 설치비를 가정한 첫해 현금 절감은 각 528만 원, 정리 시간 반영 시 약 467만 원이다. 플랫폼의 부족분 보전은 1개월 공백에도 손실이다. 임대 권한·수요·관리료 검증 UNASSESSED, 실제 접촉·계약·거래·출시 NOT_RUN.

## 이전 · [저녁 회의실 시간 분담](docs/cycle/EVENING.md)

research/busan-pilot · 실행 코드 68e09908fc816908fa79da333638022bd162e48a · [Actions PASS](https://github.com/hibi89/Dutch-Office/actions/runs/53118715090). Python 68개, Node 32개, C++ 검사 및 실험 재현. [5개 CSV](experiments/cycle/evening/) 1,182행. 두 업체가 월 8번씩 각 22만 원에 쓰는 가설이다. 8인실은 건별 대관을 10% 할인받으면 이용자 편익이 월 400원으로 줄어든다. 실제 두 팀과 주간 업체, 건물주의 수락 및 9만 원 관리료의 가치는 미확인이다. 시장성 UNASSESSED, 현장·접촉·계약·수납·상용 배포 NOT_RUN.

## 이전 · [수익모델 02](docs/cycle/PROFIT.md)

research/busan-pilot · 실행 코드 7cec2de268510d39cded2123858efeaf821eb1fc · [Actions PASS](https://github.com/hibi89/Dutch-Office/actions/runs/53116433477). Python 63개, Node 29개, C++ 검사 및 이전·신규 결과 재현. 신규 결과 10개 CSV 435행이다. 연간 본사계약형은 조건부 검증 가설이다. 실제 권한·수요·수납·시간 절감·배포 NOT_RUN. 실제 수익성 UNASSESSED.

## [1월 2일 압축 판단서](docs/cycle/SPRINT.md)

research/busan-pilot · 실행 코드 d47dc37fe36362a3a10d06cf96b84b2c1d465e7c · [Actions PASS](https://github.com/hibi89/Dutch-Office/actions/runs/53115098319). Python 56개, Node 29개, C++ 검사와 기존 결과 재현. [같은 주문 기준 비교](experiments/cycle/sprint/paired.csv)와 [비용 대조 예시](demo/sprint.html) 완료. 외부 독립 검수, 연락, 수납, 영업 및 상용 배포 NOT_RUN. 실제 수익성 UNASSESSED.

## [2027 연말 검증 설계](docs/cycle/LAUNCH2027.md)

research/busan-pilot · 코드 1888f558b8ef9174bf54cb23f6e65f99a8d02d3d · [Actions PASS](https://github.com/hibi89/Dutch-Office/actions/runs/53113985769). Python 53개, Node 8개와 C++ 검사, 기존 실험 및 [연말 검산](tests/test_launch2027.py) 4개 CSV 87행 재현. 유료 시험·현장·거래·배포 NOT_RUN. 실사업성 UNASSESSED. 월별 표기는 연말 목표를 위한 조건부 역산이다.

## 사업모델 01

**[출점과 유료 판매 보류](docs/cycle/DECISION.md)** · research/busan-pilot · 실행 코드 30d146fb21fe89a07ed5a59f707070a2a80e7243 · [GitHub Actions](https://github.com/hibi89/Dutch-Office/actions/runs/53112919643) PASS.

- **판정**. 공개 호가에 적용한 24개월 모형이다. 세 건물에서 16석부터 면적상 한도까지 [424개 조건](experiments/cycle/results/fee_bounds.csv)을 비교했다. 기본 모집에서 경로마다 수수료를 따로 정한 상한도 64.74%였다. [보고서 원가와 편익](experiments/cycle/results/refined_window.csv) 재검증으로 월 16건에서의 최초 가격 구간을 철회했다. 실수요·거래 가능 여부는 미확인이다.
- **구현**. DO-01~03 / SWU-01~03은 [별도 오프라인 계산기](demo/cycle.html)와 [건물별 CLI](experiments/cycle/README.md)로 보강했다. DO-04~08 / SWU-04~08은 [합성 지점 모형](docs/cycle/SERVICE.md)에서 신청·교체·장부·예약·명세·동의 배정을 실행했다. 실제 인증·결제 시스템과 물리 장비를 연결하지 않았다.
- **검사**. Linux Python 50개, Node 8개와 C++ 경계·장부 검사를 통과했다. 기존 1차·2차와 부산 01 결과, [사업모델 01 CSV 37개](experiments/cycle/results/)가 오프라인으로 일치했다. 로컬에서는 물만골 단독 숫자 입력 144개 조건의 경로, 금액과 통과 수를 세 건물 비교와 대조했다. 동시 보정의 비교 개수는 다르다. 자동 검증은 공개 사이트의 현재 계약 조건과 고객 반응을 확인하지 않는다.
- **완료 범위**. P0~P9 의사결정 한 차례, P7·P8은 서식과 모의 훈련까지다. 실제 접촉, 전문가의 건물별 법무·세무·안전 확인, 계약·결제·실운영, 상용 보안 검증·독립 감사와 배포는 NOT_RUN이다. 실사업성과 공식 구현 완료율은 UNASSESSED다. main 병합은 하지 않았다.

## 1차 · 이전 기록

연구 브랜치 research/busan-pilot · 1차 실험 코드 6e3555613ebb141926ec2f03abee4132c1015a7e · 기준 b32639ed00ad880daf754e8dab6fed05fa66b402.

- DO-01~03 / SWU-01~03 구현 후보. 기존 E01 재현, E02~05 가격·공실·충격 및 E06~08의 합성 비교 수행. [관찰과 한계](docs/FINDINGS.md).
- 로컬 PASS. Python 단위·통합 6개, Node 모의 DOM 2개, C++ 경계·장부 검사, 기존 표 일치, 최종 CSV 2개 전체 재실행 일치. 테스트는 작성자 자체 확인이다.
- [GitHub Actions 실행 기록](https://github.com/hibi89/Dutch-Office/actions/runs/53011933314) PASS · 기존 표와 두 결과 CSV 일치.
- SWU-04~08의 서비스 구현과 별도 독립 감사, 실제 영업, 배포는 NOT_RUN이다. 공식 완료율은 UNASSESSED다. 기존 계산기의 30·25·20 요금은 원안 비교용으로 유지한다.

## 2차 · 직접 운영과 3자 동시 충족 실험

SWU-03 후속 연구. 코드 5d6932ecf56847e7e50a054c8917bb3f836807e8. [결과](docs/BALANCE.md)와 experiments/balance/results/에 선택 전후 자료를 분리 보관했다. Python 9개 및 C++ 신규 검사 로컬 통과. 실제 가격과 고객 반응은 미검증이다.

[GitHub Actions 검증](https://github.com/hibi89/Dutch-Office/actions/runs/53012826378) PASS. 기존 실험과 신규 선정표·탐색표·검증표가 모두 재현됐다.

## 사업화 계획 · P2 조사 준비

[사업화 실행 계획](docs/ROADMAP.md)과 [부산 조사표](docs/BUSAN_RESEARCH.md)를 정리했다. P0·P1은 가설 설정과 합성 실험까지 진행했다. 계획 수립 당시 부산 조사는 미실행이었다.

## P2 · 부산 첫 공개 호가 비교

[부산 01](docs/BUSAN_01.md) · 코드 b3edf5e7158044b1043778e56c755335c79b3dbd · [GitHub Actions](https://github.com/hibi89/Dutch-Office/actions/runs/53105251629) PASS. 기존 1·2차 표와 부산 결과 CSV 3개 재현 일치. 7건 호가와 대체재 3건을 수동 확인하고 공공 카탈로그 3종의 메타데이터를 자동 추출했다. 2건의 가격 조건만 반영한 합성 실험이다. 실계약·실수요·현장 실측·외부 독립 감사는 NOT_RUN, 사업성은 UNASSESSED다.
