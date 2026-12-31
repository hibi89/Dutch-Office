# 더치오피스 현황 · 2027-01-01 KST

연구 브랜치 research/busan-pilot · 실험 코드 6e3555613ebb141926ec2f03abee4132c1015a7e · 기준 b32639ed00ad880daf754e8dab6fed05fa66b402.

- DO-01~03 / SWU-01~03 구현 후보. 기존 E01 재현, E02~05 가격·공실·충격 및 E06~08의 합성 비교 수행. [관찰과 한계](docs/FINDINGS.md).
- 로컬 PASS. Python 단위·통합 6개, Node 모의 DOM 2개, C++ 경계·장부 검사, 기존 표 일치, 최종 CSV 2개 전체 재실행 일치. 테스트는 작성자 자체 확인이다.
- [GitHub Actions 실행 기록](https://github.com/hibi89/Dutch-Office/actions/runs/53011933314) PASS · 기존 표와 두 결과 CSV 일치.
- SWU-04~08의 서비스 구현과 별도 독립 감사, 실제 영업, 배포는 NOT_RUN이다. 공식 완료율은 UNASSESSED다. 기존 계산기의 30·25·20 요금은 원안 비교용으로 유지한다.
