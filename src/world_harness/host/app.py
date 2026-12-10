"""Small FastAPI host template with independent decision and movement clocks."""
from __future__ import annotations
import asyncio, json
from dataclasses import dataclass, field
from typing import Any

@dataclass
class HostConfig:
    decision_seconds: float = 180.0
    movement_seconds: float = 20.0
    integrations: dict[str, Any] = field(default_factory=lambda: {'app_shell': None, 'credits_redeem': None, 'visit_stats': None, 'tag_deploy': None})

def create_app(harness, *, config: HostConfig | None = None, cognition=None):
    try:
        from fastapi import FastAPI, Request
        from fastapi.responses import StreamingResponse
    except ImportError as exc: raise RuntimeError('install world-harness[host] or fastapi') from exc
    cfg=config or HostConfig(); app=FastAPI(title='World Harness Host')
    subscribers: list[asyncio.Queue] = []
    async def publish(event):
        for subscriber in tuple(subscribers):
            await subscriber.put(event)
    async def decision_loop():
        while True:
            await harness.tick()
            await publish({'type': 'tick', 'snapshot': await harness.get_snapshot()})
            await asyncio.sleep(cfg.decision_seconds)
    async def movement_loop():
        while True:
            moved = await harness.advance_paths()
            if moved:
                await publish({'type': 'movement', 'arrivals': moved, 'snapshot': await harness.get_snapshot()})
            await asyncio.sleep(cfg.movement_seconds)
    @app.on_event('startup')
    async def startup():
        app.state.tasks=[asyncio.create_task(decision_loop()), asyncio.create_task(movement_loop())]
    @app.on_event('shutdown')
    async def shutdown():
        for task in getattr(app.state,'tasks',[]):
            task.cancel()
        if getattr(app.state, 'tasks', []):
            await asyncio.gather(*app.state.tasks, return_exceptions=True)
    @app.get('/healthz')
    async def healthz(): return {'ok': True, 'cognition': cognition is not None}
    @app.get('/snapshot')
    async def snapshot(): return await harness.get_snapshot()
    @app.get('/events')
    async def events():
        q=asyncio.Queue(); subscribers.append(q)
        async def stream():
            try:
                while True: yield f"data: {json.dumps(await q.get(), ensure_ascii=False)}\n\n"
            finally: subscribers.remove(q)
        return StreamingResponse(stream(), media_type='text/event-stream')
    app.state.event_subscribers=subscribers
    app.state.integrations=cfg.integrations
    return app
