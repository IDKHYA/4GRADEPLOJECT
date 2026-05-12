from __future__ import annotations

from datetime import datetime

from fastapi import Body, Depends, FastAPI, HTTPException, Query

from vending_machine.network.schemas import (
    EventBatchAck,
    MachineEventEnvelope,
    ReassignServerRequest,
    RemoteCommandAckRequest,
    RenameProductRequest,
    RemoteCommandPayload,
)
from vending_machine.server.admin_ui import render_admin_dashboard
from vending_machine.server.service import ServerIntegrationService, ServerSettings
from vending_machine.server.sync_server import EventSyncClient


def create_app(settings: ServerSettings) -> FastAPI:
    app = FastAPI(title=f"Vending Machine Integrated Server ({settings.server_id})")
    service = ServerIntegrationService(settings=settings)
    sync_client = EventSyncClient(host=settings.peer_sync_host, port=settings.peer_sync_port)
    app.state.service = service

    def get_service() -> ServerIntegrationService:
        return service

    def _event_id(prefix: str) -> str:
        return f"{prefix}-{datetime.now().strftime('%Y%m%d%H%M%S%f')}"

    def _sequence_no() -> int:
        return int(datetime.now().strftime('%H%M%S%f'))

    def _now() -> str:
        return datetime.now().strftime('%Y-%m-%d %H:%M:%S')

    def _sync_events(events: list[MachineEventEnvelope], ack: EventBatchAck, svc: ServerIntegrationService) -> None:
        for event in events:
            if event.event_id not in ack.accepted_event_ids:
                continue
            if event.source == 'server_sync':
                continue
            try:
                sync_ack = sync_client.send(settings.server_id, settings.peer_server_id, event)
                status = 'DUPLICATED' if sync_ack.duplicated else 'SYNCED'
                svc.record_sync_result(event.event_id, settings.peer_server_id, status, sync_ack.message)
            except Exception as exc:
                svc.record_sync_result(event.event_id, settings.peer_server_id, 'FAILED', str(exc))

    def _apply_and_sync(
        events: list[MachineEventEnvelope],
        svc: ServerIntegrationService,
        trigger_sync: bool = True,
    ) -> EventBatchAck:
        ack = svc.apply_events(events, trigger_sync=trigger_sync)
        if trigger_sync:
            _sync_events(events, ack, svc)
        return ack

    def _build_admin_event(
        machine_id: str,
        event_type: str,
        payload: dict,
        *,
        source: str = 'server_admin',
    ) -> MachineEventEnvelope:
        return MachineEventEnvelope(
            event_id=payload.get('audit_id') or payload.get('event_id') or _event_id('EVT'),
            machine_id=machine_id,
            server_id=settings.server_id,
            event_type=event_type,
            occurred_at=str(payload.get('event_at') or payload.get('occurred_at') or _now()),
            sequence_no=_sequence_no(),
            source=source,
            sheet_name='audit_log',
            payload=payload,
        )

    @app.get('/admin')
    def admin_dashboard_page():
        return render_admin_dashboard()

    @app.get('/api/v1/health')
    def health(svc: ServerIntegrationService = Depends(get_service)):
        svc.record_health(status='UP', detail='api_healthcheck')
        return {'status': 'UP', 'server_id': settings.server_id}

    @app.post('/api/v1/machines/{machine_id}/events:batch', response_model=EventBatchAck)
    def ingest_machine_events(
        machine_id: str,
        request_body: dict = Body(...),
        svc: ServerIntegrationService = Depends(get_service),
    ):
        raw_events = request_body.get('events', [])
        events = [MachineEventEnvelope.model_validate(item) for item in raw_events]
        for event in events:
            if event.machine_id != machine_id:
                raise HTTPException(status_code=400, detail='machine_id mismatch')
        return _apply_and_sync(events, svc, trigger_sync=True)

    @app.get('/api/v1/machines/{machine_id}/remote-commands')
    def machine_remote_commands(machine_id: str, svc: ServerIntegrationService = Depends(get_service)):
        return svc.pending_remote_commands(machine_id)

    @app.post('/api/v1/machines/{machine_id}/remote-commands/{command_id}/ack')
    def machine_remote_command_ack(
        machine_id: str,
        command_id: str,
        body: RemoteCommandAckRequest,
        svc: ServerIntegrationService = Depends(get_service),
    ):
        payload = {
            'audit_id': _event_id('ACK'),
            'event_at': _now(),
            'actor': machine_id,
            'action': 'REMOTE_COMMAND_ACK',
            'target': command_id,
            'detail': body.message or body.status,
            'command_id': command_id,
            'command_status': body.status,
            'applied_event_ids': body.applied_event_ids,
            'source_server': settings.server_id,
        }
        event = _build_admin_event(machine_id, 'REMOTE_COMMAND_ACK', payload, source='machine')
        ack = _apply_and_sync([event], svc, trigger_sync=True)
        return {'ok': True, 'accepted_event_ids': ack.accepted_event_ids}

    @app.get('/api/v1/admin/machines')
    def admin_machines(
        machine_id: str | None = None,
        svc: ServerIntegrationService = Depends(get_service),
    ):
        return svc.machine_statuses(machine_id=machine_id)

    @app.get('/api/v1/admin/alerts')
    def admin_alerts(
        machine_id: str | None = None,
        svc: ServerIntegrationService = Depends(get_service),
    ):
        return svc.active_alerts(machine_id=machine_id)

    @app.get('/api/v1/admin/stats/machines')
    def admin_machine_stats(
        machine_id: str | None = None,
        start_date: str | None = Query(default=None),
        end_date: str | None = Query(default=None),
        svc: ServerIntegrationService = Depends(get_service),
    ):
        return svc.machine_sales_stats(machine_id=machine_id, start_date=start_date, end_date=end_date)

    @app.get('/api/v1/admin/stats/machines/daily')
    def admin_machine_stats_daily(
        machine_id: str | None = None,
        start_date: str | None = Query(default=None),
        end_date: str | None = Query(default=None),
        svc: ServerIntegrationService = Depends(get_service),
    ):
        return svc.machine_sales_timeseries('daily', machine_id=machine_id, start_date=start_date, end_date=end_date)

    @app.get('/api/v1/admin/stats/machines/monthly')
    def admin_machine_stats_monthly(
        machine_id: str | None = None,
        start_date: str | None = Query(default=None),
        end_date: str | None = Query(default=None),
        svc: ServerIntegrationService = Depends(get_service),
    ):
        return svc.machine_sales_timeseries('monthly', machine_id=machine_id, start_date=start_date, end_date=end_date)

    @app.get('/api/v1/admin/stats/products')
    def admin_product_stats(
        machine_id: str | None = None,
        start_date: str | None = Query(default=None),
        end_date: str | None = Query(default=None),
        svc: ServerIntegrationService = Depends(get_service),
    ):
        return svc.product_sales_stats(machine_id=machine_id, start_date=start_date, end_date=end_date)

    @app.get('/api/v1/admin/stats/products/daily')
    def admin_product_stats_daily(
        machine_id: str | None = None,
        start_date: str | None = Query(default=None),
        end_date: str | None = Query(default=None),
        svc: ServerIntegrationService = Depends(get_service),
    ):
        return svc.product_sales_timeseries('daily', machine_id=machine_id, start_date=start_date, end_date=end_date)

    @app.get('/api/v1/admin/stats/products/monthly')
    def admin_product_stats_monthly(
        machine_id: str | None = None,
        start_date: str | None = Query(default=None),
        end_date: str | None = Query(default=None),
        svc: ServerIntegrationService = Depends(get_service),
    ):
        return svc.product_sales_timeseries('monthly', machine_id=machine_id, start_date=start_date, end_date=end_date)

    @app.get('/api/v1/admin/machines/{machine_id}/inventory')
    def admin_machine_inventory(machine_id: str, svc: ServerIntegrationService = Depends(get_service)):
        return svc.machine_inventory(machine_id)

    @app.get('/api/v1/admin/remote-commands')
    def admin_remote_commands(
        machine_id: str | None = None,
        limit: int = 100,
        svc: ServerIntegrationService = Depends(get_service),
    ):
        return svc.remote_command_history(machine_id=machine_id, limit=limit)

    @app.post('/api/v1/admin/machines/{machine_id}/products/{product_id}/rename')
    def admin_rename_product(
        machine_id: str,
        product_id: str,
        body: RenameProductRequest,
        svc: ServerIntegrationService = Depends(get_service),
    ):
        inventory = {item['product_id']: item for item in svc.machine_inventory(machine_id)}
        current_name = inventory.get(product_id, {}).get('product_name', product_id)
        remote_command = RemoteCommandPayload(
            command_type='RENAME_PRODUCT',
            machine_id=machine_id,
            command_id=_event_id('CMD'),
            issued_at=_now(),
            product_id=product_id,
            new_name=body.new_name.strip(),
            issued_by_server=settings.server_id,
        )
        payload = {
            'audit_id': _event_id('AUDIT'),
            'event_at': _now(),
            'actor': body.actor,
            'action': 'REMOTE_PRODUCT_UPDATED',
            'target': product_id,
            'detail': f'name:{current_name}->{body.new_name.strip()}',
            'changes': {'name': [current_name, body.new_name.strip()]},
            'remote_command': remote_command.model_dump(mode='json'),
        }
        event = _build_admin_event(machine_id, 'REMOTE_PRODUCT_UPDATED', payload)
        ack = _apply_and_sync([event], svc, trigger_sync=True)
        return {'ok': True, 'command_id': remote_command.command_id, 'accepted_event_ids': ack.accepted_event_ids}

    @app.post('/api/v1/admin/machines/{machine_id}/reassign-server')
    def admin_reassign_server(
        machine_id: str,
        body: ReassignServerRequest,
        svc: ServerIntegrationService = Depends(get_service),
    ):
        current = svc.machine_statuses(machine_id=machine_id)
        current_server_id = current[0]['server_id'] if current else ''
        remote_command = RemoteCommandPayload(
            command_type='REASSIGN_SERVER',
            machine_id=machine_id,
            command_id=_event_id('CMD'),
            issued_at=_now(),
            new_server_id=body.new_server_id.strip(),
            new_server_api_base_url=body.new_server_api_base_url.strip().rstrip('/'),
            issued_by_server=settings.server_id,
        )
        payload = {
            'audit_id': _event_id('AUDIT'),
            'event_at': _now(),
            'actor': body.actor,
            'action': 'SERVER_REASSIGNED',
            'target': 'machine_config',
            'detail': f'server_id:{current_server_id}->{body.new_server_id.strip()}',
            'changes': {
                'server_id': [current_server_id, body.new_server_id.strip()],
                'server_api_base_url': ['', body.new_server_api_base_url.strip().rstrip('/')],
            },
            'remote_command': remote_command.model_dump(mode='json'),
        }
        event = _build_admin_event(machine_id, 'SERVER_REASSIGNED', payload)
        ack = _apply_and_sync([event], svc, trigger_sync=True)
        return {'ok': True, 'command_id': remote_command.command_id, 'accepted_event_ids': ack.accepted_event_ids}

    @app.get('/api/v1/admin/sync-status')
    def admin_sync_status(svc: ServerIntegrationService = Depends(get_service)):
        return svc.sync_status()

    @app.get('/api/v1/admin/events/recent')
    def admin_recent_events(
        limit: int = 50,
        machine_id: str | None = None,
        start_date: str | None = Query(default=None),
        end_date: str | None = Query(default=None),
        svc: ServerIntegrationService = Depends(get_service),
    ):
        return svc.recent_events(limit=limit, machine_id=machine_id, start_date=start_date, end_date=end_date)

    return app
