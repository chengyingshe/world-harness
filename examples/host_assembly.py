"""Assemble decision and movement loops using the packaged example.

In an async startup hook, call ``start_decisions(decision_loop)`` and
``schedule_movement(scheduler, advance, seconds=1, job_id='movement')``.
The scheduler and both callbacks are supplied by the host.
"""
from world_harness.examples.host_assembly import schedule_movement, start_decisions

__all__ = ['start_decisions', 'schedule_movement']
