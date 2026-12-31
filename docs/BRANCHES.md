# 브랜치 역할

|브랜치|담당|
|---|---|
|main|승인된 기준 스냅샷|
|develop|기능 간 통합과 회귀 검사|
|feature/lease-engine|분담금·유예·적립금·월 마감|
|feature/market-gap|생활권별 공동입주 수요, 대기열과 충원|
|feature/unit-fit|통화·방문·공용 장비와 좌석 호환성|
|feature/report|업체 견적, 운영사 정산 화면과 실험 결과 표시|
|research/busan-pilot|합성 실험과 부산 파일럿 검증|

각 작업 전 원격 HEAD를 확인한다. 같은 파일은 한 담당자만 수정한다. 변경은 develop에서 통합하고 main 병합은 별도 승인을 받는다.
