from __future__ import annotations

from pathlib import Path
from typing import Iterable

from openpyxl import load_workbook

from vending_machine.network.client import MachineApiClient
from vending_machine.network.schemas import MachineEventEnvelope


ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"
WORKBOOKS = [
    DATA_DIR / "vending_machine_vm_a.xlsx",
    DATA_DIR / "vending_machine_vm_b.xlsx",
    DATA_DIR / "vending_machine_vm_c.xlsx",
]


def load_config(workbook_path: Path) -> dict[str, str]:
    wb = load_workbook(workbook_path, data_only=True)
    ws = wb["machine_config"]
    return {str(r[0]): str(r[1]) for r in ws.iter_rows(min_row=2, values_only=True) if r[0] and r[1] is not None}


def build_events(workbook_path: Path) -> list[MachineEventEnvelope]:
    wb = load_workbook(workbook_path, data_only=True)
    config = load_config(workbook_path)
    machine_id = config.get("machine_id", workbook_path.stem)
    server_id = config.get("server_id", "server1")
    seq = 1
    events: list[MachineEventEnvelope] = []

    def add_event(event_id: str, event_type: str, occurred_at: str, sheet_name: str, payload: dict) -> None:
        nonlocal seq
        if not event_id or not occurred_at:
            return
        events.append(
            MachineEventEnvelope(
                event_id=str(event_id),
                machine_id=machine_id,
                server_id=server_id,
                event_type=event_type,
                occurred_at=str(occurred_at),
                sequence_no=seq,
                source="machine",
                sheet_name=sheet_name,
                payload=payload,
            )
        )
        seq += 1

    for row in wb["sales_log"].iter_rows(min_row=2, values_only=True):
        if not row[0]:
            continue
        payload = {
            "sale_id": row[0],
            "sold_at": row[1],
            "product_id": row[2],
            "product_name": row[3],
            "unit_price": int(row[4] or 0),
            "qty": int(row[5] or 0),
            "paid_amount": int(row[6] or 0),
            "change_amount": int(row[7] or 0),
            "result": row[8] or "SUCCESS",
        }
        add_event(str(row[0]), "SALE", str(row[1]), "sales_log", payload)

    for row in wb["cash_log"].iter_rows(min_row=2, values_only=True):
        if not row[0]:
            continue
        event_type = str(row[2] or "CASH").upper()
        payload = {
            "cash_event_id": row[0],
            "event_at": row[1],
            "event_type": event_type,
            "denomination": int(row[3] or 0),
            "qty": int(row[4] or 0),
            "amount": int(row[5] or 0),
            "note": row[6] or "",
        }
        add_event(str(row[0]), event_type, str(row[1]), "cash_log", payload)

    for row in wb["stock_log"].iter_rows(min_row=2, values_only=True):
        if not row[0]:
            continue
        action = str(row[4] or "UPDATE").upper()
        payload = {
            "stock_event_id": row[0],
            "event_at": row[1],
            "product_id": row[2],
            "product_name": row[3],
            "event_type": action,
            "before_stock": int(row[5] or 0),
            "change_qty": int(row[6] or 0),
            "after_stock": int(row[7] or 0),
            "note": row[8] or "",
        }
        add_event(str(row[0]), f"STOCK_{action}", str(row[1]), "stock_log", payload)

    inventory = []
    for row in wb["products"].iter_rows(min_row=2, values_only=True):
        if not row[0]:
            continue
        inventory.append(
            {
                "product_id": row[0],
                "product_name": row[1],
                "price": int(row[2] or 0),
                "stock": int(row[3] or 0),
                "max_stock": int(row[4] or 0),
                "active": str(row[5] or "N").upper() == "Y",
                "low_stock_threshold": 2,
            }
        )
    snapshot_id = f"SNAPSHOT-BACKFILL-{machine_id}"
    snapshot_payload = {
        "audit_id": snapshot_id,
        "event_at": "2026-04-08 00:00:00",
        "actor": machine_id,
        "action": "INVENTORY_SYNC",
        "target": "machine_snapshot",
        "detail": "backfill inventory snapshot",
        "inventory": inventory,
        "config": {
            "server_id": server_id,
            "server_api_base_url": config.get("server_api_base_url", ""),
        },
    }
    add_event(snapshot_id, "ADMIN_INVENTORY_SYNC", "2026-04-08 00:00:00", "audit_log", snapshot_payload)
    return events


def publish_workbook(workbook_path: Path) -> None:
    if not workbook_path.exists():
        return
    config = load_config(workbook_path)
    client = MachineApiClient(config["server_api_base_url"], timeout=60.0)
    events = build_events(workbook_path)
    if not events:
        print(f"skip: {workbook_path.name}")
        return
    batch_size = 25
    accepted = duplicated = failed = 0
    for index in range(0, len(events), batch_size):
        batch = events[index:index + batch_size]
        ack = client.publish_events(config["machine_id"], batch)
        accepted += len(ack.accepted_event_ids)
        duplicated += len(ack.duplicated_event_ids)
        failed += len(ack.failed_event_ids)
        print(f"{workbook_path.name} batch {index // batch_size + 1}: accepted={len(ack.accepted_event_ids)} duplicated={len(ack.duplicated_event_ids)} failed={len(ack.failed_event_ids)}")
    print(workbook_path.name, len(events), accepted, duplicated, failed)


def main() -> None:
    for workbook in WORKBOOKS:
        publish_workbook(workbook)


if __name__ == "__main__":
    main()
