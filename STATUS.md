# 더치오피스 현황 · 2027-01-01 KST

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
