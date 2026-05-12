# 자판기 네트워크 통합 시스템

## 1. 프로젝트 개요
이 프로젝트는 Excel 기반 자판기 관리 프로그램을 `자판기 3대 + 서버 2대` 구조의 네트워크 통합 시스템으로 확장한 버전입니다. 각 자판기는 로컬 Excel을 자체 저장소로 유지하고, 판매/환불/재고/관리자 작업 등의 이벤트를 서버로 전송합니다. 서버는 자판기 상태, 통계, 알림, 원격 명령을 통합 관리하며, `server1`과 `server2`는 TCP 소켓으로 실시간 동기화됩니다.

현재 구현 목표는 다음 요구사항을 충족하는 것입니다.
- 자판기 3대와 서버 2대 구성
- 자판기 로컬 관리자와 서버 관리자 동시 지원
- 자판기와 서버 간 이벤트 전송
- 서버 간 실시간 데이터 동기화
- 자판기별 실시간 재고 파악
- 일별/월별 매출 통계 제공
- 저재고 / 품절 알림 제공
- 음료 이름 변경을 로컬과 원격 모두 지원
- 담당 서버 변경을 서버 관리자에서 원격 지원
- 멀티스레드 사용이 코드 수준에서 명확하게 드러남

---

## 2. 현재 시스템 구성

### 2.1 서버 구성
현재 서버는 2대로 구성됩니다.
- `server1`
- `server2`

기본 실행 포트는 다음과 같습니다.
- `server1` API: `http://127.0.0.1:8001`
- `server2` API: `http://127.0.0.1:8002`
- `server1` TCP 동기화 포트: `127.0.0.1:9101`
- `server2` TCP 동기화 포트: `127.0.0.1:9102`

실행 파일:
- `run_network_servers.bat`
- `run_server1.bat`
- `run_server2.bat`

### 2.2 자판기 구성
현재 시연 기준 자판기는 3대입니다.
- `VM-A`
- `VM-B`
- `VM-C`

기본 연결 구조:
- `VM-A -> server1`
- `VM-B -> server1`
- `VM-C -> server2`

실행 파일:
- `run_vm_a_gui.bat`
- `run_vm_b_gui.bat`
- `run_vm_c_gui.bat`

워크북 생성 스크립트:
- `scripts/bootstrap_three_machines.py`

### 2.3 전체 네트워크 구조
```text
[VM-A] -- FastAPI / JSON --> [server1] -- TCP Socket Sync --> [server2]
[VM-B] -- FastAPI / JSON --> [server1] -- TCP Socket Sync --> [server2]
[VM-C] -- FastAPI / JSON --> [server2] -- TCP Socket Sync --> [server1]
```

핵심 원칙:
- 자판기와 서버 간은 `FastAPI + HTTP + JSON`
- 서버와 서버 간은 `TCP 소켓 + 길이 헤더 + JSON + SHA-256 체크섬`
- 동기화 단위는 전체 상태가 아니라 `이벤트(Event)`
- 자판기 로컬 저장소는 Excel 유지
- 서버 저장소는 현재 SQLite 기반

---

## 3. 기술 스택

### 3.1 공통
- Python 3.x

### 3.2 자판기 로컬 애플리케이션
- `openpyxl`: Excel 파일 읽기/쓰기
- `PySide6`: GUI
- `argparse`: CLI

주요 파일:
- `src/vending_machine/presentation/pyside_gui.py`
- `src/vending_machine/presentation/cli.py`
- `src/vending_machine/app/service.py`
- `src/vending_machine/infra/excel_repository.py`

### 3.3 자판기 -> 서버 통신
- `FastAPI`: 서버 API 제공
- `httpx`: 자판기 클라이언트가 서버 호출
- `Pydantic`: 이벤트 / 명령 / ACK 스키마 검증
- `JSON`: 통신 페이로드

주요 파일:
- `src/vending_machine/network/client.py`
- `src/vending_machine/network/gateway.py`
- `src/vending_machine/network/runtime.py`
- `src/vending_machine/network/schemas.py`

### 3.4 서버 저장소 및 조회
- `SQLAlchemy`: ORM 및 세션 관리
- 현재 실제 서버 DB: `SQLite`
- 실행 DB 파일:
  - `data/server/server1.db`
  - `data/server/server2.db`

주의:
- 설계 목표는 `PostgreSQL` 입니다.
- 현재 시연 및 개발 환경에서는 실행 편의를 위해 `SQLite` 를 사용합니다.
- 즉 문서상 목표 저장소는 PostgreSQL, 실제 현재 동작 저장소는 SQLite입니다.

주요 파일:
- `src/vending_machine/server/db.py`
- `src/vending_machine/server/models.py`
- `src/vending_machine/server/service.py`

### 3.5 서버 간 동기화
- `socket`: TCP 소켓 통신
- `struct`: 길이 헤더 처리
- `hashlib.sha256`: 페이로드 체크섬 검증
- `JSON`: 서버 간 이벤트 페이로드

주요 파일:
- `src/vending_machine/network/sync_protocol.py`
- `src/vending_machine/server/sync_server.py`
- `src/vending_machine/server/api.py`

### 3.6 서버 관리자 UI
- FastAPI가 직접 HTML 관리자 화면 제공
- 한국어 UI
- 날짜 필터
- 자판기별 상세 페이지
- 원격 관리 탭
- 표 + 막대 그래프 + 원형 그래프

주요 파일:
- `src/vending_machine/server/admin_ui.py`

---

## 4. 자판기 저장소 구조

### 4.1 자판기 DB는 Excel
자판기 쪽 저장소는 Excel 파일입니다. 각 자판기는 독립 워크북을 사용합니다.

현재 주요 Excel 파일:
- `data/vending_machine.xlsx`
- `data/vending_machine_template.xlsx`
- `data/vending_machine_gui_demo.xlsx`
- `data/vending_machine_from_legacy.xlsx`
- `data/vending_machine_vm_a.xlsx`
- `data/vending_machine_vm_b.xlsx`
- `data/vending_machine_vm_c.xlsx`

### 4.2 자판기별 네트워크 큐 파일
각 자판기는 독립 큐 파일을 가집니다.
- `data/vending_machine_vm_a.network_queue.json`
- `data/vending_machine_vm_a.network_queue.json.meta`
- `data/vending_machine_vm_b.network_queue.json`
- `data/vending_machine_vm_b.network_queue.json.meta`
- `data/vending_machine_vm_c.network_queue.json`
- `data/vending_machine_vm_c.network_queue.json.meta`

이 큐 파일은 다음 역할을 합니다.
- 서버 전송 전 이벤트 임시 저장
- 네트워크 장애 시 재전송 대기
- 이벤트 시퀀스 번호 추적

### 4.3 자판기 Excel 시트
기본 사용 시트:
- `products`
- `cash_inventory`
- `machine_config`
- `session_state`
- `sales_log`
- `cash_log`
- `stock_log`
- `audit_log`

핵심 의미:
- `products`: 상품 정보와 재고
- `cash_inventory`: 자판기 보유 현금
- `machine_config`: 자판기 설정, 서버 연결 정보
- `session_state`: 현재 사용자 투입 세션
- `sales_log`, `cash_log`, `stock_log`, `audit_log`: 이벤트 로그

---

## 5. 서버 DB 구조

### 5.1 현재 서버 DB
현재 실제 실행 서버는 SQLite를 사용합니다.
- `data/server/server1.db`
- `data/server/server2.db`

### 5.2 주요 테이블
현재 핵심 테이블은 아래와 같습니다.
- `machines`
- `products`
- `machine_products`
- `machine_status`
- `machine_cash_status`
- `machine_events`
- `sales_events`
- `stock_events`
- `cash_events`
- `admin_actions`
- `alerts`
- `remote_commands`
- `remote_command_ack`
- `server_sync_log`
- `server_health_log`

### 5.3 테이블 역할
- `machines`: 자판기 식별자, 담당 서버, 마지막 상태
- `machine_products`: 자판기별 상품명, 가격, 재고, 임계치
- `machine_events`: 모든 원본 이벤트 로그
- `sales_events`: 판매 이벤트 집계용 로그
- `stock_events`: 재고 변화 로그
- `cash_events`: 현금 입출금 로그
- `admin_actions`: 관리자 조작 이력
- `alerts`: 저재고 / 품절 알림
- `remote_commands`: 서버가 자판기에 보낸 원격 명령
- `remote_command_ack`: 자판기의 명령 수행 ACK
- `server_sync_log`: 서버 간 이벤트 동기화 결과

---

## 6. 이벤트 기반 통신 구조

### 6.1 자판기 -> 서버 이벤트 전송
자판기에서 로컬 Excel 저장 후 서버로 전송되는 주요 이벤트:
- `INSERT`
- `SALE`
- `REFUND`
- `STOCK_SALE`
- `STOCK_REFILL`
- `STOCK_OUT_OF_STOCK`
- `STOCK_MANUAL_ADJUST`
- `ADMIN_PRODUCT_UPDATED`
- `ADMIN_PRODUCT_REFILL_TO_MAX`
- `ADMIN_PRODUCT_STOCK_ADJUSTED`
- `ADMIN_INVENTORY_SYNC`
- `ADMIN_CASH_REFILL_TO_MINIMUM`
- `ADMIN_CASH_COLLECT`
- `ADMIN_PASSWORD_CHANGED`
- `REMOTE_PRODUCT_UPDATED`
- `REMOTE_COMMAND_ACK`
- `SERVER_REASSIGNED`
- `ADMIN_SERVER_CONFIG_APPLIED`

공통 필드:
- `event_id`
- `machine_id`
- `server_id`
- `event_type`
- `occurred_at`
- `sequence_no`
- `sheet_name`
- `payload`
- `source`

### 6.2 서버 간 동기화
서버1과 서버2는 이벤트 단위로 동기화합니다.
- 동기화 방식: TCP 소켓
- 패킷 형식: 길이 헤더 + JSON 페이로드 + 체크섬
- 응답: ACK
- 상태 기록: `server_sync_log`

즉 임의의 자판기가 어느 서버로 먼저 전송하더라도, 최종적으로 두 서버가 같은 이벤트를 가지도록 설계되어 있습니다.

---

## 7. 원격 관리 기능

### 7.1 로컬 관리자 기능
자판기 현장에서 가능한 로컬 관리자 기능:
- 재고 보충
- 현금 회수
- 현금 보충
- 비밀번호 변경
- 상품명 / 가격 / 최대 재고 / 슬롯 번호 변경
- 재고 수동 조정

### 7.2 서버 관리자 원격 기능
서버 관리자 화면에서 가능한 원격 기능:
- 특정 자판기의 특정 음료 이름 변경
- 특정 자판기의 담당 서버 변경
- 원격 명령 상태 확인

원격 명령 방식:
1. 서버 관리자 UI에서 명령 생성
2. 서버 DB `remote_commands` 저장
3. 자판기 네트워크 스레드가 주기적으로 명령 조회
4. 자판기 로컬 Excel 반영
5. 자판기가 서버로 ACK 전송
6. 서버1 / 서버2가 해당 이력을 동기화

관련 API:
- `POST /api/v1/admin/machines/{machine_id}/products/{product_id}/rename`
- `POST /api/v1/admin/machines/{machine_id}/reassign-server`
- `GET /api/v1/machines/{machine_id}/remote-commands`
- `POST /api/v1/machines/{machine_id}/remote-commands/{command_id}/ack`

---

## 8. 멀티스레드 구조
과제 요구사항을 만족하기 위해 멀티스레드가 코드에 명시적으로 사용됩니다.

### 8.1 자판기 측 멀티스레드
자판기 GUI는 최소 2개 흐름으로 동작합니다.
- 메인 GUI / 판매 처리 흐름
- 네트워크 동기화 및 원격 명령 수신 스레드

주요 파일:
- `src/vending_machine/network/worker.py`
- `src/vending_machine/presentation/pyside_gui.py`

네트워크 스레드 역할:
- 이벤트 큐 flush
- 서버 원격 명령 polling
- 원격 명령 로컬 적용
- ACK 재전송
- 10초 간격 재고 스냅샷 동기화
- 네트워크 실패 시 재시도

### 8.2 서버 측 멀티스레드 근거
서버 쪽에서도 멀티스레드 설명이 가능합니다.
- FastAPI 요청 처리
- TCP 동기화 수신 스레드

주요 파일:
- `src/vending_machine/server/sync_server.py`

---

## 9. 서버 관리자 화면
기본 접속 주소:
- `http://127.0.0.1:8001/admin`
- `http://127.0.0.1:8002/admin`

현재 화면 구성:
- `통합 현황`
- `자판기별 상세`
- `원격 관리`

### 9.1 통합 현황
- 자판기별 매출 비교
- 상품 매출 비중
- 자판기 상태 표
- 자판기 일별 / 월별 매출
- 상품 일별 / 월별 매출
- 활성 알림
- 최근 이벤트
- 서버 동기화 상태

### 9.2 자판기별 상세
- 특정 자판기 상태
- 상품 재고 상세
- 해당 자판기 최근 이벤트
- 해당 자판기 일별 / 월별 매출

### 9.3 원격 관리
- 음료 이름 원격 변경
- 담당 서버 원격 변경
- 원격 명령 상태 확인

### 9.4 날짜 필터
지원하는 기간 필터:
- 오늘
- 최근 7일
- 최근 30일
- 전체
- 시작일 / 종료일 직접 지정

현재 구현은 브라우저 로컬 날짜 기준으로 동작하도록 보정되어 있습니다.

---

## 10. 알림 동작 방식

### 10.1 알림 종류
- `LOW_STOCK`: 저재고
- `OUT_OF_STOCK`: 품절

### 10.2 발생 조건
- `OUT_OF_STOCK`: 재고가 `0`일 때
- `LOW_STOCK`: 재고가 `1 이상`이고 `임계치 이하`일 때

기본 임계치는 자판기 상품별 `low_stock_threshold` 값을 사용합니다.

### 10.3 해제 조건
재고를 다시 채우면 서버는 현재 `machine_products` 상태를 기준으로 알림을 다시 계산합니다.
즉 다음 경로에서 알림 해제가 반영됩니다.
- 재고 보충 이벤트 처리 시 즉시 재평가
- 자판기 재고 스냅샷(`ADMIN_INVENTORY_SYNC`) 수신 시 재평가
- 관리자 화면에서 알림 목록 / 자판기 재고 조회 시 현재 재고 기준 재계산

이 로직 덕분에 `재고를 채웠는데도 계속 알림에 남아 있는 문제`를 줄이도록 보강했습니다.

---

## 11. 이벤트 유형 한글화 및 색상 체계
서버 관리자 화면에서는 원본 이벤트 코드를 그대로 노출하지 않고, 이해하기 쉬운 한국어 배지로 변환해 표시합니다.

### 11.1 이벤트 유형 표
| 원본 유형 | 관리자 화면 표시명 | 의미 |
| --- | --- | --- |
| `INSERT` | 금액 투입 | 사용자가 돈을 넣음 |
| `SALE` | 판매 완료 | 실제 구매 성공 |
| `STOCK_SALE` | 재고 차감 | 판매로 인해 재고 감소 |
| `REFUND` | 환불 | 사용자에게 환불 |
| `DISPENSE_CHANGE` | 잔돈 배출 | 잔돈이 배출됨 |
| `COLLECT` | 현금 회수 | 관리자 현금 수거 |
| `REFILL_CASH` | 잔돈 보충 | 관리자 잔돈 보충 |
| `STOCK_REFILL` | 재고 보충 | 재고를 채움 |
| `STOCK_OUT_OF_STOCK` | 품절 처리 | 품절 상태 기록 |
| `STOCK_MANUAL_ADJUST` | 재고 수동 조정 | 관리자 수동 재고 조정 |
| `ADMIN_PRODUCT_UPDATED` | 로컬 상품 수정 | 자판기 로컬 관리자에서 상품 정보 수정 |
| `REMOTE_PRODUCT_UPDATED` | 원격 상품 수정 | 서버 관리자에서 상품명 변경 명령 생성 |
| `REMOTE_COMMAND_ACK` | 원격 명령 적용 | 자판기가 원격 명령을 적용하고 ACK 전송 |
| `ADMIN_INVENTORY_SYNC` | 재고 동기화 | 자판기가 전체 상품/재고 스냅샷 전송 |
| `ADMIN_PRODUCT_REFILL_TO_MAX` | 최대 재고 보충 | 관리자 최대치 재고 보충 기록 |
| `ADMIN_PRODUCT_STOCK_ADJUSTED` | 재고 조정 기록 | 재고 수동 조정 감사 로그 |
| `ADMIN_CASH_REFILL_TO_MINIMUM` | 잔돈 기준치 보충 | 최소 잔돈 기준까지 보충 |
| `ADMIN_CASH_COLLECT` | 현금 수거 기록 | 현금 회수 감사 로그 |
| `ADMIN_PASSWORD_CHANGED` | 관리자 비밀번호 변경 | 비밀번호 변경 기록 |
| `ADMIN_SERVER_CONFIG_APPLIED` | 서버 설정 적용 | 자판기에서 서버 변경 적용 완료 |
| `SERVER_REASSIGNED` | 서버 재할당 | 서버 관리자에서 담당 서버 변경 명령 생성 |

### 11.2 원격 명령 유형 표
| 원본 유형 | 관리자 화면 표시명 | 의미 |
| --- | --- | --- |
| `RENAME_PRODUCT` | 음료 이름 변경 | 특정 상품 이름 원격 변경 |
| `REASSIGN_SERVER` | 담당 서버 변경 | 자판기 담당 서버 원격 변경 |

### 11.3 색상 표
| 색상 계열 | 적용 대상 | 의미 |
| --- | --- | --- |
| 초록 | `SALE`, `STOCK_REFILL`, `REFILL_CASH`, `ADMIN_PRODUCT_REFILL_TO_MAX`, `ADMIN_CASH_REFILL_TO_MINIMUM`, `REMOTE_COMMAND_ACK`, `ADMIN_SERVER_CONFIG_APPLIED` | 정상 처리 / 성공 반영 |
| 노랑 | `REFUND`, `COLLECT`, `STOCK_MANUAL_ADJUST`, `ADMIN_PRODUCT_STOCK_ADJUSTED`, `ADMIN_CASH_COLLECT`, `ADMIN_PASSWORD_CHANGED`, `REMOTE_PRODUCT_UPDATED`, `SERVER_REASSIGNED`, 원격 명령 유형 | 관리자 조작 / 주의성 작업 |
| 빨강 | `STOCK_OUT_OF_STOCK` | 품절 / 위험 상태 |
| 기본색 | `INSERT`, `STOCK_SALE`, `DISPENSE_CHANGE`, `ADMIN_PRODUCT_UPDATED`, `ADMIN_INVENTORY_SYNC` | 정보성 흐름 |

---

## 12. 주요 API 목록

### 12.1 자판기 이벤트 수신
- `POST /api/v1/machines/{machine_id}/events:batch`

### 12.2 자판기 원격 명령
- `GET /api/v1/machines/{machine_id}/remote-commands`
- `POST /api/v1/machines/{machine_id}/remote-commands/{command_id}/ack`

### 12.3 관리자 조회 API
- `GET /api/v1/admin/machines`
- `GET /api/v1/admin/stats/machines`
- `GET /api/v1/admin/stats/products`
- `GET /api/v1/admin/stats/machines/daily`
- `GET /api/v1/admin/stats/machines/monthly`
- `GET /api/v1/admin/stats/products/daily`
- `GET /api/v1/admin/stats/products/monthly`
- `GET /api/v1/admin/alerts`
- `GET /api/v1/admin/events/recent`
- `GET /api/v1/admin/machines/{machine_id}/inventory`
- `GET /api/v1/admin/sync-status`
- `GET /api/v1/admin/remote-commands`

### 12.4 관리자 원격 제어 API
- `POST /api/v1/admin/machines/{machine_id}/products/{product_id}/rename`
- `POST /api/v1/admin/machines/{machine_id}/reassign-server`

---

## 13. 실행 방법

### 13.1 서버 실행
```powershell
cd "C:\Users\dheod\Downloads\자판기 다시\vending-machine\vending_machine_refactor"
.\run_network_servers.bat
```

### 13.2 자판기 3대 GUI 실행
```powershell
.\run_vm_a_gui.bat
.\run_vm_b_gui.bat
.\run_vm_c_gui.bat
```

### 13.3 CLI 테스트 예시
```powershell
python -m vending_machine.presentation.cli --workbook data\vending_machine_vm_a.xlsx insert --amount 500
python -m vending_machine.presentation.cli --workbook data\vending_machine_vm_a.xlsx buy --product-id P002
```

---

## 14. 현재 구현 상태 요약
현재 기준으로 구현된 핵심 기능은 다음과 같습니다.
- 자판기 3대 독립 워크북 분리
- 자판기별 독립 큐 파일 분리
- 자판기와 서버 간 FastAPI 이벤트 전송
- 서버1 / 서버2 TCP 실시간 동기화
- 서버 관리자 한국어 UI
- 통합 현황 / 자판기별 상세 / 원격 관리 탭 분리
- 날짜 필터, 표, 막대 그래프, 원형 그래프 제공
- 로컬 관리자 음료 이름 변경 지원
- 서버 관리자 원격 음료 이름 변경 지원
- 서버 관리자 담당 서버 변경 지원
- 자판기 네트워크 워커 스레드 추가
- 원격 명령 큐 / ACK 구조 추가
- 이벤트 유형 한국어 배지화
- 원격 명령 유형 한국어 배지화
- 알림 재계산 기반 해제 로직 보강
- 자판기 스냅샷 기반 전체 재고 동기화

### 현재 실제 저장소 기준 정리
- 자판기 저장소: Excel
- 자판기와 서버 간: FastAPI + JSON
- 서버 저장소: SQLite
- 서버와 서버 간: TCP 소켓 + JSON + SHA-256 체크섬
- 설계상 목표 서버 저장소: PostgreSQL

---

## 15. 유의사항 및 후속 확장

### 15.1 현재 유의사항
- 현재 서버 저장소는 SQLite 기반입니다. 운영형 확장 시 PostgreSQL 전환이 필요합니다.
- 과거 복제 워크북의 오래된 이벤트 중 일부는 `event_id`가 겹칠 수 있어, 전 머신의 과거 이력을 100% 동일하게 재적재하려면 별도 마이그레이션이 필요합니다.
- 관리자 화면 변경 사항은 서버 재시작 후 반영됩니다.

### 15.2 후속 확장 포인트
- SQLite -> PostgreSQL 전환
- 다중 서버 레지스트리 구조
- 서버 3대 이상 확장
- 서버 관리자에서 더 많은 원격 제어 기능 제공
- 알림 메시지 푸시 방식 고도화
- React 프론트엔드 분리
