import asyncio
from types import SimpleNamespace

from world_harness import host
from world_harness.examples import host_assembly


def test_host_assembly_and_legacy_imports():
    assert host.schedule_movement is host_assembly.schedule_movement
    assert host.start_decisions is host_assembly.start_decisions

    async def task():
        return 42

    async def run():
        assert await host.start_decisions(task) == 42
    asyncio.run(run())

    scheduler = SimpleNamespace(add_job=lambda *args, **kwargs: (args, kwargs))
    assert host.schedule_movement(scheduler, task, seconds=1, job_id='move') == (
        (task, 'interval'), dict(seconds=1, id='move', max_instances=1, coalesce=True))
