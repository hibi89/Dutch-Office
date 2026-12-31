# 05　브랜치 운영

모든 브랜치는 같은 최초 설계 커밋에서 분기한다. 작업은 담당 브랜치에서 수행하고 develop 대상 PR로 통합한다. main 반영은 별도 승인 후 진행한다.

| 브랜치 | 책임 | 작업 범위 |
|---|---|---|
| main | 승인된 공개 설계 기준 | 최초 설계와 검토된 변경 |
| develop | 통합·회귀 | 공통 계약, 통합 테스트 |
| feature/lease-engine | 월별 수취·역전 시점 | src/lease, tests/lease |
| feature/market-gap | 상권·분류 연결 | src/market, tests/market |
| feature/unit-fit | 설비·수요·부담 판단 | src/fit, tests/fit |
| feature/report | 계산기와 공유용 출력 | demo, src/report, tests/report |
| research/busan-pilot | 실험과 평가 기준 | research, 합성 사례 및 비식별 집계만 |

최초 작업은 계산기 회귀시험과 합성 입력 계약이다. 임대 계산과 공급 집계는 독립 구현이 가능하다. 호실 적합성은 공급 계약 확정 후, 통합 보고는 각 엔진 출력 확정 후 연결한다. 파일럿은 별도로 설계할 수 있다. 이 표는 운영 규칙이며 서버 보호 설정은 별개다.
