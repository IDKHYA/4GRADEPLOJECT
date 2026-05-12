from __future__ import annotations

import json
import shutil
from pathlib import Path

from openpyxl import load_workbook


ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"
SOURCE_CANDIDATES = [
    DATA_DIR / "vending_machine.xlsx",
    DATA_DIR / "vending_machine_template.xlsx",
    DATA_DIR / "vending_machine_gui_demo.xlsx",
]
TARGETS = [
    ("vending_machine_vm_a.xlsx", "VM-A", "server1", "http://127.0.0.1:8001"),
    ("vending_machine_vm_b.xlsx", "VM-B", "server1", "http://127.0.0.1:8001"),
    ("vending_machine_vm_c.xlsx", "VM-C", "server2", "http://127.0.0.1:8002"),
]


def main() -> None:
    source = next((path for path in SOURCE_CANDIDATES if path.exists()), None)
    if source is None:
        raise SystemExit("기준 워크북을 찾을 수 없습니다.")

    for filename, machine_id, server_id, api_base_url in TARGETS:
        target = DATA_DIR / filename
        shutil.copyfile(source, target)
        workbook = load_workbook(target)
        sheet = workbook["machine_config"]
        config = {str(row[0].value): row[1] for row in sheet.iter_rows(min_row=2) if row[0].value}
        config["machine_id"] = machine_id
        config["server_id"] = server_id
        config["server_api_base_url"] = api_base_url
        config["network_enabled"] = "Y"

        if sheet.max_row > 1:
            sheet.delete_rows(2, sheet.max_row - 1)
        for key, value in config.items():
            sheet.append([key, value])
        workbook.save(target)

        queue_path = target.with_suffix(".network_queue.json")
        queue_meta_path = target.with_suffix(".network_queue.json.meta")
        queue_path.write_text("[]", encoding="utf-8")
        queue_meta_path.write_text(json.dumps({"last_sequence": 0}, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"prepared: {target.name} -> {machine_id} / {server_id}")


if __name__ == "__main__":
    main()