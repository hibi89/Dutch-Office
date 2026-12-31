# 다음 작업자에게

2027-01-01 KST · 최초 설계판. 초기화 기준 94131e7ef57144c6b192699a15e3aae6fbcd24ce. 설계판은 git log -1 -- README.md 로 확인한다. 요구사항과 작업 범위는 REQUIREMENTS.md 참조.

1. README와 docs/ENGINE.md, docs/VALIDATION.md를 읽고 demo/index.html의 입력과 결과를 대조한다.
2. feature/lease-engine에서 RM-01~05 자동 시험을 먼저 고정한다. 계산기와 동일한 입력 계약으로 월별 계산을 확장한다.
3. feature/market-gap에서는 과거 엔진 접근권과 사용 조건을 별도 확인한다. 접근이 없으면 합성 CSV만으로 어댑터를 검증한다.
4. 출력의 결측·보류·제외와 비교 시점 기준을 통합한다. 변경 경로, 검증 결과, 미수행 항목을 남긴다.

제작 범위는 공개 설계와 단순 계산기다. 실제 건물 분석, 입점 중개, 유료 모집, 서비스 배포와 개인정보 수집은 시작하지 않았다.
