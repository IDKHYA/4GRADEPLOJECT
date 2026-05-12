from __future__ import annotations

import hashlib
import json
import socket
import struct
from typing import Any

from pydantic import BaseModel

from vending_machine.network.schemas import ServerSyncPacket, SyncAck

HEADER_SIZE = 4
MAX_PACKET_SIZE = 1024 * 1024


def calculate_checksum(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def build_sync_packet(packet: ServerSyncPacket) -> bytes:
    return build_json_message(packet)


def build_json_message(message: BaseModel | dict[str, Any]) -> bytes:
    if isinstance(message, BaseModel):
        body = message.model_dump_json().encode("utf-8")
    else:
        body = json.dumps(message, ensure_ascii=False).encode("utf-8")
    if len(body) > MAX_PACKET_SIZE:
        raise ValueError(f"패킷 크기가 너무 큽니다: {len(body)} bytes")
    return struct.pack("!I", len(body)) + body


def read_json_message(sock: socket.socket) -> dict[str, Any]:
    header = _recv_exact(sock, HEADER_SIZE)
    length = struct.unpack("!I", header)[0]
    if length <= 0:
        raise ValueError("패킷 본문 길이가 올바르지 않습니다.")
    if length > MAX_PACKET_SIZE:
        raise ValueError(f"패킷 크기가 허용 범위를 초과했습니다: {length} bytes")
    body = _recv_exact(sock, length)
    return json.loads(body.decode("utf-8"))


def read_sync_packet(sock: socket.socket) -> ServerSyncPacket:
    packet = ServerSyncPacket.model_validate(read_json_message(sock))
    expected = calculate_checksum(packet.event.model_dump_json().encode("utf-8"))
    if packet.checksum != expected:
        raise ValueError("동기화 패킷 checksum 검증에 실패했습니다.")
    return packet


def read_sync_ack(sock: socket.socket) -> SyncAck:
    return SyncAck.model_validate(read_json_message(sock))


def _recv_exact(sock: socket.socket, size: int) -> bytes:
    chunks = bytearray()
    while len(chunks) < size:
        chunk = sock.recv(size - len(chunks))
        if not chunk:
            raise ConnectionError("소켓 수신이 중간에 종료되었습니다.")
        chunks.extend(chunk)
    return bytes(chunks)
