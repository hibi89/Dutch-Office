# AGENTS — RentMaru

Project: RentMaru | 렌트마루 · 독립 상가 임대 전략 및 공백상권 분석 프로젝트. Independent work area for parallel implementation.
Policy authority: hibi89/hackathon-command-center-2026 at exact SHA 6dd2aa116b35868a7b8324db15dcd53987ed6034.
Central execution: https://github.com/hibi89/hackathon-command-center-2026/blob/6dd2aa116b35868a7b8324db15dcd53987ed6034/docs/strategy/OWNER_DEV_EXECUTION_CANONICAL_20261116.md (§0J)
SWU standard: https://github.com/hibi89/hackathon-command-center-2026/blob/6dd2aa116b35868a7b8324db15dcd53987ed6034/docs/strategy/GPT6_HIGH_STANDARD_WORK_UNIT_20261117.md (§0E)

## Mission and precedence
Latest user instructions and approved final blueprint/safety rules outrank project task notes. Refresh canonical remote HEAD before work. Initial bootstrapping does NOT authorize implementation scope or claim that a product is built.

## P1 development
Use SWU-CPAA for critical-path and dependency-aware READY selection and SWU-WE for 1..6 actual independent functional SWUs per chat turn when safe. Implement real caller-to-callee BE/FE/API/DB/CLI and core failure paths; preserve REQ/SWU IDs, allowed paths and interface contracts. Multiple independent GPT chats require distinct areas, one integration owner, shared base SHA and no conflicting writes.

On actual no-progress failure: two attempts -> ISOLATED_REDESIGN_PENDING, redesigned two further attempts -> SOLMAX_BATCH_PENDING. Essential high-risk blockage may request expertise earlier. Documentation/CI polling do not count as implementation. P1 syntax/type/smoke and urgent safety gates remain; P2 full CI, integration, security, browser, recovery and independent audit are NOT automatically done.

## Safety
All new repos are PUBLIC. Never publish secrets, non-public designs, customer files or personal data.
No paid calls, customer data export, privilege expansion, secrets, destructive database writes, force push, main merge, Production, domain, commercial release or deletion without explicit owner approval. Protect original code, backup and history. Unrun checks must be NOT_RUN; unknown implementation or verification rate must be UNASSESSED. Exact branch/SHA and paths are required for progress reporting.

## RentMaru 작업 규칙

원격 HEAD와 현재 브랜치를 확인하고 HANDOFF.md, STATUS.md, docs/BRANCHES.md, 담당 명세와 실제 구현을 대조한다. 독립 브랜드와 저장소 경계를 유지한다. 공개 파일·로그·테스트·이슈에 개인정보, 실제 주소, 원본 계약, 키, 타 프로젝트 비공개 자료를 남기지 않는다. 합성값과 관측값을 구별하고 근거 없는 확률·매출·수익 보장을 금한다. 수식 변경 시 RM-01~05를 재검증한다. 개발 통합과 상용 출시를 구분한다. 별도 승인 없이 main 병합, 유료 서비스, 고객 접촉, 배포와 권한 변경을 하지 않는다.
