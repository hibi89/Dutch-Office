# RentMaru 요구사항과 개발 순서

2027-01-01 KST · 독립 제품의 설계 기준. 상용 승인 및 성과 검증은 별도다.

|요구사항|작업|입력과 결과|선행 작업|허용 경로|수용 시험|
|---|---|---|---|---|---|
|REQ-01|SWU-01|임대 조건 → 기간별 수취액·동률·역전점|합성 입력|src/lease, tests/lease|RM-01~05|
|REQ-02|SWU-02|상가 자료 → 중복 제거·반경별 공급|합성 CSV|src/market, tests/market|RM-06~07|
|REQ-03|SWU-03|설비·수요·고정비 → 보류 근거와 필요 거래량|SWU-02|src/fit, tests/fit|RM-08~09|
|REQ-04|SWU-04|판단 근거·합계 → 소유주용과 공유용 보고서|SWU-01~03|demo, src/report, tests/report|RM-01~10|
|REQ-05|SWU-05|부산 파일럿 설계 → 비식별 검증 기록|실제 접촉 전 별도 승인|research|[파일럿 기준](docs/VALIDATION.md)|

[계산식](docs/ENGINE.md) · [데이터 계약](docs/ARCHITECTURE.md) · [수용 조건](docs/VALIDATION.md) · [사업 가설](docs/BUSINESS.md)

SWU-01의 기존 36개월 계산기는 참조용 시제품이다. 월별 원장과 실데이터 연계는 후속 개발 범위다. 후속 확장인 복수 호실 조합 및 장기 영업 지속 분석은 데이터 적합성과 실제 수요를 확인한 뒤 별도로 검증한다.
