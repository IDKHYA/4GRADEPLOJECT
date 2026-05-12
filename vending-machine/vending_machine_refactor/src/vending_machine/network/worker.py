from __future__ import annotations

import threading
import time
from datetime import datetime
from pathlib import Path

from vending_machine.app.service import VendingMachineService
from vending_machine.infra.excel_repository import ExcelMachineRepository
from vending_machine.network.client import RemoteCommandApiClient
from vending_machine.network.config import MachineNetworkConfig
from vending_machine.network.gateway import MachineNetworkGateway
from vending_machine.network.runtime import commit_local_and_publish
from vending_machine.network.schemas import MachineEventEnvelope, RemoteCommandRecord


class MachineNetworkWorker(threading.Thread):
    def __init__(self, workbook_path: Path, interval_seconds: float = 2.0):
        super().__init__(daemon=True, name=f"machine-network-worker:{workbook_path.stem}")
        self.workbook_path = workbook_path
        self.interval_seconds = interval_seconds
        self._stop_event = threading.Event()
        self._last_snapshot_monotonic = 0.0

    def stop(self) -> None:
        self._stop_event.set()

    def run(self) -> None:
        while not self._stop_event.wait(self.interval_seconds):
            try:
                self.sync_once()
            except Exception:
                continue

    def sync_once(self) -> None:
        repo = ExcelMachineRepository(self.workbook_path)
        state = repo.load_state()
        gateway = MachineNetworkGateway.create(self.workbook_path, state.config)
        if gateway is not None:
            gateway.flush_pending()
            self._publish_snapshot(gateway, state)
        config = MachineNetworkConfig.from_sources(self.workbook_path, state.config)
        if not config or not config.enabled:
            return
        client = RemoteCommandApiClient(config.server_api_base_url)
        commands = client.fetch_remote_commands(config.machine_id)
        for command in commands:
            self._apply_command(repo, command, client)

    def _publish_snapshot(self, gateway: MachineNetworkGateway, state) -> None:
        now_tick = time.monotonic()
        if now_tick - self._last_snapshot_monotonic < 10.0:
            return
        now_text = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        snapshot_id = f"SNAPSHOT-{gateway.config.machine_id}-{int(now_tick * 1000)}"
        inventory = [
            {
                "product_id": product.product_id,
                "product_name": product.name,
                "price": product.price,
                "stock": product.stock,
                "max_stock": product.max_stock,
                "active": product.active,
                "low_stock_threshold": 2,
            }
            for product in state.products.values()
        ]
        payload = {
            "audit_id": snapshot_id,
            "event_at": now_text,
            "actor": gateway.config.machine_id,
            "action": "INVENTORY_SYNC",
            "target": "machine_snapshot",
            "detail": "inventory snapshot sync",
            "inventory": inventory,
            "config": {
                "server_id": gateway.config.server_id,
                "server_api_base_url": gateway.config.server_api_base_url,
            },
        }
        envelope = MachineEventEnvelope(
            event_id=snapshot_id,
            machine_id=gateway.config.machine_id,
            server_id=gateway.config.server_id,
            event_type="ADMIN_INVENTORY_SYNC",
            occurred_at=now_text,
            sequence_no=gateway.queue.next_sequence(),
            source="machine",
            sheet_name="audit_log",
            payload=payload,
        )
        gateway.queue.append([envelope])
        gateway.flush_pending()
        self._last_snapshot_monotonic = now_tick

    def _apply_command(
        self,
        repo: ExcelMachineRepository,
        command: RemoteCommandRecord,
        command_client: RemoteCommandApiClient,
    ) -> None:
        state = repo.load_state()
        session = repo.load_session()
        service = VendingMachineService(state=state, session=session)
        applied_events = []
        try:
            payload = command.payload
            command_type = command.command_type.upper()
            if command_type == "RENAME_PRODUCT":
                product_id = str(payload.get("product_id", ""))
                new_name = str(payload.get("new_name", "")).strip()
                applied_events = service.update_product(
                    product_id,
                    name=new_name,
                    actor="remote_server",
                    extra_payload={
                        "origin": "remote_apply",
                        "remote_command_id": command.command_id,
                    },
                )
            elif command_type == "REASSIGN_SERVER":
                applied_events = service.reassign_server(
                    str(payload.get("new_server_id", "")),
                    str(payload.get("new_server_api_base_url", "")),
                    actor="remote_server",
                    action="SERVER_CONFIG_APPLIED",
                    extra_payload={
                        "origin": "remote_apply",
                        "remote_command_id": command.command_id,
                    },
                )
            else:
                raise ValueError(f"지원하지 않는 원격 명령입니다: {command.command_type}")

            commit_local_and_publish(repo, self.workbook_path, service.state, service.session, applied_events)
            applied_event_ids = [str(event.payload.get("audit_id") or event.payload.get("event_id") or "") for event in applied_events]
            command_client.acknowledge_remote_command(
                str(payload.get("machine_id") or service.state.config.get("machine_id", "")),
                command.command_id,
                status="APPLIED",
                message="remote command applied",
                applied_event_ids=[event_id for event_id in applied_event_ids if event_id],
            )
        except Exception as exc:
            command_client.acknowledge_remote_command(
                str(command.payload.get("machine_id", "")),
                command.command_id,
                status="FAILED",
                message=str(exc),
                applied_event_ids=[],
            )
