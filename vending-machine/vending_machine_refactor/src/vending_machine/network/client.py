from __future__ import annotations

from typing import Iterable

import httpx

from vending_machine.network.schemas import (
    EventBatchAck,
    EventBatchRequest,
    MachineEventEnvelope,
    RemoteCommandAckRequest,
    RemoteCommandRecord,
)


class MachineApiClient:
    def __init__(self, base_url: str, timeout: float = 5.0):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

    def publish_events(self, machine_id: str, events: Iterable[MachineEventEnvelope]) -> EventBatchAck:
        payload = EventBatchRequest(events=list(events))
        response = httpx.post(
            f"{self.base_url}/api/v1/machines/{machine_id}/events:batch",
            json=payload.model_dump(mode="json"),
            timeout=self.timeout,
        )
        response.raise_for_status()
        return EventBatchAck.model_validate(response.json())


class RemoteCommandApiClient:
    def __init__(self, base_url: str, timeout: float = 5.0):
        self.base_url = base_url.rstrip('/')
        self.timeout = timeout

    def fetch_remote_commands(self, machine_id: str) -> list[RemoteCommandRecord]:
        response = httpx.get(
            f"{self.base_url}/api/v1/machines/{machine_id}/remote-commands",
            timeout=self.timeout,
        )
        response.raise_for_status()
        return [RemoteCommandRecord.model_validate(item) for item in response.json()]

    def acknowledge_remote_command(
        self,
        machine_id: str,
        command_id: str,
        *,
        status: str = 'APPLIED',
        message: str = '',
        applied_event_ids: list[str] | None = None,
    ) -> dict:
        payload = RemoteCommandAckRequest(
            status=status,
            message=message,
            applied_event_ids=applied_event_ids or [],
        )
        response = httpx.post(
            f"{self.base_url}/api/v1/machines/{machine_id}/remote-commands/{command_id}/ack",
            json=payload.model_dump(mode='json'),
            timeout=self.timeout,
        )
        response.raise_for_status()
        return response.json()
