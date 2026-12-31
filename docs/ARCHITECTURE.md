# 03　구현 계약

## 구성

현재 동작하는 부분은 demo/index.html의 단순 계산기다. 아래는 후속 구현 설계다. Windows 11, Python 3.11, 표준 라이브러리 CSV·SQLite와 로컬 HTML부터 시작한다. 외부 유료 API와 서버는 필수 의존성이 아니다.

| 단계 | 입력 → 출력 | 중단 또는 대체 |
|---|---|---|
| 접수 | 호실 조건 → 검증한 Case | 주소 중복·단위 오류 시 보완 요청 |
| 공급 | 상가 스냅샷 → 반경별 업종 집계 | 자료 누락 시 UNKNOWN |
| 수요 | 주거·업무·현장 관찰 → 근거 목록 | 근거 없으면 공급 현황만 |
| 경쟁 | 비교 지역 → 밀도·개폐업 변화 | 분류 변경 시 시계열 단절 표시 |
| 호실 | 시설표 → 업종별 제약 | 필수 정보 누락 시 HOLD |
| 영업 지속 | 기간별 인허가 기록 → 집단 통계 | 표본과 관측기간 미달 시 미표시 |
| 부담 | 동의한 비용 범위 → 필요 매출 | 민감 자료가 없으면 가상 범위 |
| 임대 전략 | 시나리오 → 월별 합계와 역전 지점 | 기간 중복 시 거부 |
| 복수 호실 | 후보 조합 → 충돌·보완 관계 | 후속 단계에만 구현 |
| 보고 | 근거·판정·계산 → 소유주용 및 공유용 | 근거 누락·합계 불일치 시 차단 |

## 데이터 구조

- Case(case_id, as_of, area_m2, floor, permitted_use, access, facilities, consent_scope)
- Source(source_id, publisher, snapshot_date, coverage, terms, schema_version, checksum)
- Observation(case_id, source_id, category_code, radius_m, count, status, evidence_id)
- Scenario(case_id, scenario_id, rent_krw, vacant_months, free_months, missed_months, cost_krw)
- Decision(case_id, candidate, state, evidence_ids, counter_evidence, checks, rule_version)
- Outcome(case_id, consent_scope, observed_at, actual_move_in, rent_received, business_status)

원본 주소와 식별자 연결표는 공개 저장소 외부에서 보관한다. 기준일 이후 자료를 과거 예측에 섞지 않는다. 동일 거래를 중복 수집하면 원본 키를 우선하고 불명확한 중복은 검토함으로 보낸다. 결측·관측 0·수집 실패를 구분한다.

## 원천과 재사용

- [소진공 상가정보](https://www.data.go.kr/data/15083033/fileData.do)에서 업종과 좌표를 확인한다. 과거 공백상권 247개 분류는 버전을 확인하고 대응표를 검수한다. 기존 소스와 데이터는 자동 편입하지 않는다.
- [일반음식점 인허가](https://www.data.go.kr/data/15154916/openapi.do)는 대상 업종에서만 사용한다. 폐업일, 인허가일, 상태 변경과 누락을 대조한다.
- [한국부동산원](https://www.reb.or.kr/r-one/portal/gis/rcsGisViewerPage.do)은 조사 권역과 분기의 배경 자료다. 개별 점포의 예상 공실로 환산하지 않는다.
- 각 원천의 사용·표시·재배포 조건을 확인하기 전에는 원본을 배포하지 않는다. 민간 서비스 자료는 비교 대상으로만 둔다.

## 검증과 보관

결정론적 계산 결과를 먼저 기록하고 AI는 근거 번호가 붙은 문장 초안만 작성한다. 숫자와 출처를 다시 대조한다. 신분증·신용정보·계약서 원본은 받지 않는다. 사진 식별정보를 제거하며 원자료는 시범 납품 후 30일 이내 삭제를 사전 합의한다. 추적 관찰은 별도 동의와 기간이 있을 때만 수행한다.
