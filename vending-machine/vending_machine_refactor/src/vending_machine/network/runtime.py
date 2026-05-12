from __future__ import annotations

from pathlib import Path
from typing import Iterable

from vending_machine.app.dto import DomainEvent
from vending_machine.infra.excel_repository import ExcelMachineRepository


def commit_local_and_publish(
    repo: ExcelMachineRepository,
    workbook_path: Path,
    state,
    session,
    events: Iterable[DomainEvent],
) -> None:
    event_list = list(events)
    repo.commit(state, session, event_list)

    try:
        from vending_machine.network.gateway import MachineNetworkGateway
    except ModuleNotFoundError:
        # 선택 기능인 네트워크 모듈이 없는 실행 환경에서는 로컬 저장만 수행한다.
        return

    try:
        gateway = MachineNetworkGateway.create(workbook_path=workbook_path, state_config=state.config)
    except Exception:
        # 네트워크 설정 오류가 로컬 저장 성공을 되돌리지 않게 한다.
        return
    if gateway is None:
        return
    try:
        # UI 반응성을 위해 여기서는 큐에만 넣고 즉시 반환한다.
        # 실제 서버 전송은 MachineNetworkWorker가 백그라운드에서 처리한다.
        gateway.enqueue_domain_events(event_list)
    except Exception:
        return
