from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field


class MachineEventEnvelope(BaseModel):
    event_id: str
    machine_id: str
    server_id: str
    event_type: str
    occurred_at: str
    sequence_no: int
    schema_version: str = "1"
    source: Literal["machine", "server_sync", "server_admin"] = "machine"
    sheet_name: str
    payload: dict[str, Any] = Field(default_factory=dict)


class EventBatchRequest(BaseModel):
    events: list[MachineEventEnvelope]


class EventBatchAck(BaseModel):
    accepted_event_ids: list[str] = Field(default_factory=list)
    duplicated_event_ids: list[str] = Field(default_factory=list)
    failed_event_ids: list[str] = Field(default_factory=list)
    sync_triggered: bool = False


class ServerSyncPacket(BaseModel):
    packet_type: Literal["EVENT_SYNC"] = "EVENT_SYNC"
    source_server: str
    target_server: str
    event: MachineEventEnvelope
    checksum: str


class SyncAck(BaseModel):
    ack: bool
    event_id: str
    duplicated: bool = False
    message: str = "OK"


class RenameProductRequest(BaseModel):
    new_name: str
    actor: str = "server_admin"


class ReassignServerRequest(BaseModel):
    new_server_id: str
    new_server_api_base_url: str
    actor: str = "server_admin"


class RemoteCommandPayload(BaseModel):
    command_type: Literal["RENAME_PRODUCT", "REASSIGN_SERVER"]
    machine_id: str
    command_id: str
    version: int = 1
    issued_at: str
    product_id: str | None = None
    new_name: str | None = None
    new_server_id: str | None = None
    new_server_api_base_url: str | None = None
    issued_by_server: str | None = None


class RemoteCommandRecord(BaseModel):
    command_id: str
    machine_id: str
    command_type: str
    status: str
    payload: dict[str, Any] = Field(default_factory=dict)
    issued_at: str
    applied_at: str | None = None
    updated_at: str | None = None
    last_message: str = ""


class RemoteCommandAckRequest(BaseModel):
    status: Literal["APPLIED", "FAILED"] = "APPLIED"
    message: str = ""
    applied_event_ids: list[str] = Field(default_factory=list)
