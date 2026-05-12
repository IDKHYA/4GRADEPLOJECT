# 자판기 네트워크 통합 관리 시스템

Excel 기반 단일 자판기 관리 프로그램을 `자판기 3대 + 통합 서버 2대` 구조로 확장한 네트워크 프로그래밍 프로젝트입니다.  
자판기는 로컬 Excel 파일을 저장소로 사용하고, 판매/환불/재고/관리자 작업 이벤트를 서버로 전송합니다. 서버는 자판기 상태, 재고, 매출 통계, 알림, 원격 명령을 관리하며, 두 서버는 TCP 소켓으로 이벤트를 실시간 동기화합니다.

## 핵심 특징

- 자판기 3대(`VM-A`, `VM-B`, `VM-C`) 독립 실행
- 서버 2대(`server1`, `server2`) 이중 구성
- 자판기 로컬 저장소: Excel
- 서버 저장소: SQLite
- 자판기 -> 서버: FastAPI HTTP JSON 이벤트 전송
- 서버 -> 서버: TCP Socket 기반 이벤트 동기화
- TCP 패킷 구조: `4바이트 길이 헤더 + UTF-8 JSON 본문`
- SHA-256 checksum으로 서버 간 동기화 패킷 검증
- 클라이언트 연결별 멀티스레드 처리
- 소켓 timeout, 최대 패킷 크기 제한, framed ACK 적용
- 네트워크 실패 시 자판기별 큐 파일에 이벤트 보관 후 재전송
- 서버 관리자 웹 UI 제공
- 원격 상품명 변경, 담당 서버 변경 명령 지원
- 저재고/품절 알림, 일별/월별 매출 통계 지원
- 구매/투입 UI는 서버 응답을 기다리지 않고 즉시 반영
- 서버 전송은 백그라운드 네트워크 워커가 비동기로 처리

## 시스템 구조

```text
┌────────────┐      HTTP JSON       ┌────────────┐
│   VM-A     │ ───────────────────> │            │
│   VM-B     │ ───────────────────> │  server1   │
└────────────┘                      │ API 8001   │
                                    │ TCP 9101   │
                                    └─────┬──────┘
                                          │
                                          │ TCP Socket Sync
                                          │ Length Header + JSON + Checksum
                                          │
                                    ┌─────▼──────┐
┌────────────┐      HTTP JSON       │            │
│   VM-C     │ ───────────────────> │  server2   │
└────────────┘                      │ API 8002   │
                                    │ TCP 9102   │
                                    └────────────┘
```

기본 연결 구조:

| 자판기 | 담당 서버 | API 주소 |
| --- | --- | --- |
| `VM-A` | `server1` | `http://127.0.0.1:8001` |
| `VM-B` | `server1` | `http://127.0.0.1:8001` |
| `VM-C` | `server2` | `http://127.0.0.1:8002` |

서버 포트:

| 서버 | 관리자/API | TCP 동기화 |
| --- | --- | --- |
| `server1` | `http://127.0.0.1:8001` | `127.0.0.1:9101` |
| `server2` | `http://127.0.0.1:8002` | `127.0.0.1:9102` |

## 기술 스택

| 영역 | 기술 |
| --- | --- |
| 언어 | Python 3.11 이상 |
| GUI | PySide6 |
| 로컬 저장소 | Excel, openpyxl |
| 서버 API | FastAPI, Uvicorn |
| HTTP 클라이언트 | httpx |
| 데이터 검증 | Pydantic |
| 서버 DB | SQLite, SQLAlchemy |
| 서버 간 통신 | Python socket, TCP |
| 패킷 처리 | struct, JSON, UTF-8 |
| 무결성 검증 | hashlib.sha256 |
| 테스트 | pytest |

## 폴더 구조

```text
vending_machine_refactor/
├─ data/
│  ├─ server/
│  │  ├─ server1.db
│  │  └─ server2.db
│  ├─ vending_machine_vm_a.xlsx
│  ├─ vending_machine_vm_b.xlsx
│  ├─ vending_machine_vm_c.xlsx
│  └─ *.network_queue.json
├─ scripts/
│  ├─ bootstrap_three_machines.py
│  └─ backfill_server_from_workbooks.py
├─ src/vending_machine/
│  ├─ app/
│  ├─ domain/
│  ├─ infra/
│  ├─ network/
│  │  ├─ client.py
│  │  ├─ gateway.py
│  │  ├─ queue.py
│  │  ├─ runtime.py
│  │  ├─ schemas.py
│  │  ├─ sync_protocol.py
│  │  └─ worker.py
│  ├─ presentation/
│  │  ├─ cli.py
│  │  └─ pyside_gui.py
│  └─ server/
│     ├─ api.py
│     ├─ admin_ui.py
│     ├─ db.py
│     ├─ models.py
│     ├─ runner.py
│     ├─ service.py
│     └─ sync_server.py
├─ tests/
├─ run_network_servers.bat
├─ run_server1.bat
├─ run_server2.bat
├─ run_vm_a_gui.bat
├─ run_vm_b_gui.bat
└─ run_vm_c_gui.bat
```

## 실행 전 준비

### 1. 프로젝트 폴더 이동

```powershell
cd "C:\Users\dheod\Documents\자판기 다시\vending-machine\vending_machine_refactor"
```

### 2. Python 버전 확인

```powershell
python --version
```

권장 버전은 Python 3.11 이상입니다.

### 3. 패키지 설치

```powershell
python -m pip install -r requirements.txt
```

또는 개발 모드로 설치하려면:

```powershell
python -m pip install -e .
```

필요 패키지:

```text
openpyxl
PySide6
fastapi
uvicorn
httpx
SQLAlchemy
pydantic
pytest
```

### 4. 자판기 3대 워크북 생성

처음 실행 전 아래 명령으로 `VM-A`, `VM-B`, `VM-C`용 Excel 파일을 생성합니다.

```powershell
python scripts\bootstrap_three_machines.py
```

생성되는 주요 파일:

```text
data\vending_machine_vm_a.xlsx
data\vending_machine_vm_b.xlsx
data\vending_machine_vm_c.xlsx
```

## 실행 방법

### 방법 A. 배치 파일로 실행

가장 쉬운 방법입니다.

#### 1. 서버 2대 실행

```powershell
.\run_network_servers.bat
```

또는 서버를 각각 따로 실행할 수 있습니다.

```powershell
.\run_server1.bat
.\run_server2.bat
```

#### 2. 자판기 GUI 실행

각 자판기 GUI를 별도 창으로 실행합니다.

```powershell
.\run_vm_a_gui.bat
.\run_vm_b_gui.bat
.\run_vm_c_gui.bat
```

#### 3. 서버 관리자 화면 접속

브라우저에서 아래 주소로 접속합니다.

```text
http://127.0.0.1:8001/admin
http://127.0.0.1:8002/admin
```

### 방법 B. 명령어로 직접 실행

#### server1 실행

```powershell
python -m vending_machine.server.runner `
  --server-id server1 `
  --database-url sqlite:///./data/server/server1.db `
  --peer-server-id server2 `
  --peer-sync-host 127.0.0.1 `
  --peer-sync-port 9102 `
  --sync-host 127.0.0.1 `
  --sync-port 9101 `
  --host 127.0.0.1 `
  --port 8001
```

#### server2 실행

```powershell
python -m vending_machine.server.runner `
  --server-id server2 `
  --database-url sqlite:///./data/server/server2.db `
  --peer-server-id server1 `
  --peer-sync-host 127.0.0.1 `
  --peer-sync-port 9101 `
  --sync-host 127.0.0.1 `
  --sync-port 9102 `
  --host 127.0.0.1 `
  --port 8002
```

#### VM-A GUI 실행

```powershell
python -m vending_machine.presentation.pyside_gui data\vending_machine_vm_a.xlsx
```

#### VM-B GUI 실행

```powershell
python -m vending_machine.presentation.pyside_gui data\vending_machine_vm_b.xlsx
```

#### VM-C GUI 실행

```powershell
python -m vending_machine.presentation.pyside_gui data\vending_machine_vm_c.xlsx
```

## 시연 순서

1. `run_network_servers.bat` 또는 `run_server1.bat`, `run_server2.bat`로 서버 2대를 실행합니다.
2. `run_vm_a_gui.bat`, `run_vm_b_gui.bat`, `run_vm_c_gui.bat`로 자판기 3대를 실행합니다.
3. 자판기에서 금액을 투입하고 상품을 구매합니다.
4. `http://127.0.0.1:8001/admin`에 접속해 매출, 재고, 이벤트가 반영되는지 확인합니다.
5. `http://127.0.0.1:8002/admin`에도 같은 이벤트가 동기화되는지 확인합니다.
6. 관리자 화면의 원격 관리 탭에서 상품명을 변경합니다.
7. 자판기 네트워크 워커가 명령을 가져가 로컬 Excel에 반영하고 ACK를 전송하는지 확인합니다.
8. 담당 서버 변경 기능을 실행해 특정 자판기의 서버 연결 정보가 바뀌는지 확인합니다.

## 주요 기능

### 자판기 GUI

- 상품 목록 표시
- 현금 투입
- 상품 구매
- 잔돈 반환
- 관리자 모드
- 상품명/가격/재고/활성 상태 수정
- 현금 보충/회수
- 관리자 비밀번호 변경
- 네트워크 워커 자동 실행

### 서버 관리자 UI

관리자 화면은 FastAPI 서버가 직접 제공합니다.

```text
http://127.0.0.1:8001/admin
http://127.0.0.1:8002/admin
```

제공 화면:

- 통합 현황
- 자판기별 상세
- 원격 관리

확인 가능한 데이터:

- 자판기별 현재 잔액
- 자판기별 누적 현금
- 상품별 재고
- 일별/월별 자판기 매출
- 일별/월별 상품 매출
- 저재고/품절 알림
- 최근 이벤트
- 서버 동기화 상태
- 원격 명령 이력

### 원격 관리

서버 관리자 화면에서 자판기에 명령을 보낼 수 있습니다.

- 음료 이름 변경
- 담당 서버 변경

동작 흐름:

```text
관리자 UI에서 명령 생성
-> 서버 DB remote_commands 저장
-> 자판기 네트워크 워커가 주기적으로 명령 조회
-> 자판기 Excel에 명령 적용
-> 자판기가 ACK 이벤트 전송
-> server1/server2에 동기화
```

## 네트워크 구현 상세

### 자판기 -> 서버

자판기는 로컬 작업을 먼저 Excel에 저장한 뒤 서버로 이벤트를 전송합니다.

```text
자판기 GUI/CLI
-> DomainEvent 생성
-> Excel 저장
-> OutboundEventQueue 저장
-> UI 즉시 반영
-> 백그라운드 네트워크 워커가 FastAPI 서버로 HTTP POST
-> 서버 ACK 수신 후 성공한 이벤트 큐에서 제거
```

구매/금액 투입/환불 같은 사용자 조작은 서버 응답을 기다리지 않습니다.  
사용자 화면은 로컬 Excel 반영 직후 즉시 갱신되고, 서버 반영은 `MachineNetworkWorker`가 1초 주기로 처리합니다. 이 구조 덕분에 서버 간 동기화나 일시적인 네트워크 지연이 있어도 자판기 UI 반응이 느려지지 않습니다.

관련 파일:

- `src/vending_machine/network/client.py`
- `src/vending_machine/network/gateway.py`
- `src/vending_machine/network/queue.py`
- `src/vending_machine/network/runtime.py`
- `src/vending_machine/network/worker.py`

### 서버 -> 서버 TCP 동기화

서버 간 동기화는 직접 TCP 소켓으로 구현했습니다.

패킷 형식:

```text
[4 bytes: body length][UTF-8 JSON body]
```

JSON 본문 예시:

```json
{
  "packet_type": "EVENT_SYNC",
  "source_server": "server1",
  "target_server": "server2",
  "event": {
    "event_id": "SALE-001",
    "machine_id": "VM-A",
    "server_id": "server1",
    "event_type": "SALE",
    "occurred_at": "2026-05-12 14:00:00",
    "sequence_no": 1,
    "schema_version": "1",
    "source": "machine",
    "sheet_name": "sales_log",
    "payload": {}
  },
  "checksum": "sha256..."
}
```

보완된 안정성:

- 요청과 응답 모두 길이 헤더 사용
- `_recv_exact()`로 부분 수신 처리
- 최대 패킷 크기 `1MB` 제한
- SHA-256 checksum 검증
- checksum 실패 시 실패 ACK 반환
- 클라이언트 소켓 timeout 적용
- 접속 클라이언트별 스레드 처리
- SQLite 동시 쓰기 충돌 방지를 위한 DB 적용 락

관련 파일:

- `src/vending_machine/network/sync_protocol.py`
- `src/vending_machine/server/sync_server.py`
- `src/vending_machine/server/service.py`

## 서버 DB 테이블

주요 테이블:

| 테이블 | 역할 |
| --- | --- |
| `machines` | 자판기 기본 정보, 담당 서버 |
| `products` | 상품 마스터 |
| `machine_products` | 자판기별 상품/재고 |
| `machine_status` | 자판기 현재 상태 |
| `machine_cash_status` | 자판기 현금 상태 |
| `machine_events` | 모든 원본 이벤트 |
| `sales_events` | 판매 이벤트 |
| `stock_events` | 재고 이벤트 |
| `cash_events` | 현금 이벤트 |
| `admin_actions` | 관리자 작업 이력 |
| `alerts` | 저재고/품절 알림 |
| `remote_commands` | 원격 명령 |
| `remote_command_ack` | 원격 명령 ACK |
| `server_sync_log` | 서버 간 동기화 결과 |
| `server_health_log` | 서버 상태 기록 |

## API 목록

### 자판기 API

| Method | Path | 설명 |
| --- | --- | --- |
| `POST` | `/api/v1/machines/{machine_id}/events:batch` | 자판기 이벤트 일괄 수신 |
| `GET` | `/api/v1/machines/{machine_id}/remote-commands` | 자판기 원격 명령 조회 |
| `POST` | `/api/v1/machines/{machine_id}/remote-commands/{command_id}/ack` | 원격 명령 결과 ACK |

### 관리자 조회 API

| Method | Path | 설명 |
| --- | --- | --- |
| `GET` | `/api/v1/health` | 서버 상태 확인 |
| `GET` | `/api/v1/admin/machines` | 자판기 목록/상태 |
| `GET` | `/api/v1/admin/alerts` | 활성 알림 |
| `GET` | `/api/v1/admin/stats/machines` | 자판기별 매출 통계 |
| `GET` | `/api/v1/admin/stats/products` | 상품별 매출 통계 |
| `GET` | `/api/v1/admin/stats/machines/daily` | 자판기 일별 통계 |
| `GET` | `/api/v1/admin/stats/machines/monthly` | 자판기 월별 통계 |
| `GET` | `/api/v1/admin/stats/products/daily` | 상품 일별 통계 |
| `GET` | `/api/v1/admin/stats/products/monthly` | 상품 월별 통계 |
| `GET` | `/api/v1/admin/machines/{machine_id}/inventory` | 자판기별 재고 |
| `GET` | `/api/v1/admin/events/recent` | 최근 이벤트 |
| `GET` | `/api/v1/admin/sync-status` | 서버 동기화 상태 |
| `GET` | `/api/v1/admin/remote-commands` | 원격 명령 이력 |

### 관리자 제어 API

| Method | Path | 설명 |
| --- | --- | --- |
| `POST` | `/api/v1/admin/machines/{machine_id}/products/{product_id}/rename` | 상품명 원격 변경 |
| `POST` | `/api/v1/admin/machines/{machine_id}/reassign-server` | 담당 서버 원격 변경 |

## CLI 사용 예시

GUI 없이 CLI로도 자판기 기능을 테스트할 수 있습니다.

```powershell
python -m vending_machine.presentation.cli --workbook data\vending_machine_vm_a.xlsx insert --amount 500
python -m vending_machine.presentation.cli --workbook data\vending_machine_vm_a.xlsx buy --product-id P001
python -m vending_machine.presentation.cli --workbook data\vending_machine_vm_a.xlsx refund
```

## 테스트

전체 테스트 실행:

```powershell
python -m pytest
```

현재 검증 상태:

```text
16 passed
```

네트워크 관련 테스트:

```powershell
python -m pytest tests\test_sync_server.py tests\test_network_gateway.py
```

검증 항목:

- TCP 동기화 서버가 이벤트를 수신하고 저장하는지
- checksum 실패 시 실패 ACK를 반환하는지
- 응답도 길이 헤더 방식으로 읽히는지
- 여러 클라이언트가 동시에 접속해도 처리되는지
- 자판기 이벤트 전송 실패 시 큐에 남는지

## 포트폴리오 관점의 구현 포인트

### 1. 단순 소켓 예제가 아니라 실제 도메인 이벤트를 전송

문자열 echo 서버가 아니라 자판기 판매/재고/관리자 작업 이벤트를 구조화된 JSON으로 전송합니다.

### 2. TCP 메시지 경계 문제 해결

TCP는 바이트 스트림이므로 메시지 경계가 없습니다.  
이를 해결하기 위해 고정 길이 헤더에 본문 길이를 넣고, 수신자는 해당 길이만큼 정확히 읽습니다.

### 3. 서버 간 데이터 무결성 검증

이벤트 본문 기준 SHA-256 checksum을 계산하고 수신 서버에서 검증합니다.

### 4. 멀티스레드 TCP 서버

서버는 accept 루프를 유지하면서 각 클라이언트 연결을 별도 스레드에서 처리합니다.

### 5. 장애 대응 큐

자판기는 서버 전송 실패 시 이벤트를 `.network_queue.json`에 남기고, 네트워크 워커가 이후 다시 전송합니다.

### 6. 로컬 저장과 서버 동기화 분리

자판기는 네트워크가 실패해도 Excel 저장은 유지합니다.  
즉, 로컬 동작과 서버 동기화가 분리되어 있습니다.

### 7. UI 반응성 최적화

구매 버튼을 누를 때 서버 통신을 기다리지 않고 로컬 저장과 큐 적재까지만 즉시 수행합니다.  
서버 전송, 서버 DB 반영, 서버 간 TCP 동기화는 백그라운드 워커가 처리하므로 사용자는 버튼 입력 직후 바로 결과를 확인할 수 있습니다.

## 현재 한계와 확장 방향

현재 프로젝트는 과제/시연 환경에 맞춰 SQLite와 로컬 실행을 기준으로 구성되어 있습니다.

확장 가능 방향:

- SQLite -> PostgreSQL 전환
- TCP 서버 스레드풀 적용
- 서버 3대 이상 동기화 구조
- 서버 레지스트리 기반 peer 관리
- 관리자 UI를 React 등 별도 프론트엔드로 분리
- 인증/권한 기능 추가
- Docker Compose 실행 환경 구성
- 운영 로그/모니터링 추가

## 실행 문제 해결

### 패키지를 찾을 수 없다는 오류

```powershell
python -m pip install -r requirements.txt
```

또는:

```powershell
python -m pip install -e .
```

### 한글이 깨질 때

PowerShell에서 아래 환경 변수를 설정한 뒤 실행합니다.

```powershell
$env:PYTHONUTF8="1"
$env:PYTHONIOENCODING="utf-8"
```

배치 파일에는 위 설정이 포함되어 있습니다.

### 포트가 이미 사용 중일 때

기본 포트는 `8001`, `8002`, `9101`, `9102`입니다.  
이미 사용 중이면 실행 명령에서 `--port`, `--sync-port` 값을 바꿔 실행합니다.

### 자판기 파일이 없을 때

```powershell
python scripts\bootstrap_three_machines.py
```

## 라이선스

학습 및 포트폴리오 목적의 자판기 네트워크 프로그래밍 프로젝트입니다.
