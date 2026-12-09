"""Budget reservation, usage auditing, and narrative response streaming."""
import asyncio
import json
import logging
import os
import re

import httpx

log = logging.getLogger(__name__)


async def reserve(pool, kind, ip_key=None, *, caps, ip_cap):
    """Rollback all increments if any cap is full; commit audit before network IO."""
    class Exhausted(Exception):
        pass
    try:
        async with pool.acquire() as conn, conn.transaction():
            today = await conn.fetchval("SELECT (clock_timestamp() AT TIME ZONE 'Asia/Shanghai')::date")
            scopes = [(kind, caps[kind])]
            if kind == 'chat':
                scopes.append(('ip:' + ip_key, ip_cap))
            for scope, limit in scopes:
                if not await conn.fetchval('''INSERT INTO npc_ai_quota(real_day,scope,used) VALUES($1,$2,1)
                    ON CONFLICT(real_day,scope) DO UPDATE SET used=npc_ai_quota.used+1
                    WHERE npc_ai_quota.used<$3 RETURNING used''', today, scope, limit):
                    raise Exhausted
            return await conn.fetchval("INSERT INTO npc_ai_audit(kind,attempted,reason) VALUES($1,true,'interrupted') RETURNING id", kind)
    except Exhausted:
        return None


async def audit(pool, kind, audit_id, reason, usage=None):
    if audit_id is None:
        await pool.execute('INSERT INTO npc_ai_audit(kind,attempted,reason) VALUES($1,false,$2)', kind, reason)
    else:
        def count(key):
            value = (usage or {}).get(key)
            return value if type(value) is int and 0 <= value <= 2147483647 else None
        await pool.execute('''UPDATE npc_ai_audit SET fallback=$2,reason=$3,prompt_tokens=$4,completion_tokens=$5
            WHERE id=$1''', audit_id, reason != 'ok', reason, count('prompt_tokens'), count('completion_tokens'))


def settings():
    """Resolve the current LLM channel, with legacy SUB2API names as overrides.

    The deployed channel is configured by LLM_* (matching core.py).  SUB2API_*
    remains an explicit per-field compatibility override for older environments.
    """
    base = (os.getenv('SUB2API_BASE_URL') or os.getenv('LLM_BASE_URL') or '').strip()
    key = (os.getenv('SUB2API_KEY') or os.getenv('LLM_API_KEY') or '').strip()
    model = (os.getenv('SUB2API_CHAT_MODEL') or os.getenv('LLM_CHAT_MODEL') or '').strip()
    if not base or not key or not model:
        return None
    return (base.rstrip('/'), key, model)


async def relay(messages, streaming, config, *, timeout):
    base, key, model = config
    payload = dict(model=model, messages=messages, max_tokens=1024 if streaming else 512, stream=streaming)
    if streaming:
        payload['stream_options'] = {'include_usage': True}
    async with httpx.AsyncClient(timeout=timeout, trust_env=False, headers={'Authorization': f'Bearer {key}'}) as client:
        async with client.stream('POST', base + '/chat/completions', json=payload) as response:
            response.raise_for_status()
            if not streaming:
                doc = json.loads(await response.aread())
                yield doc['choices'][0]['message']['content'], doc.get('usage')
                return
            finished = False
            async for line in response.aiter_lines():
                if not line.startswith('data:'):
                    continue
                data = line[5:].strip()
                if data == '[DONE]':
                    finished = True
                    break
                doc = json.loads(data)
                choice = (doc.get('choices') or [{}])[0]
                yield (choice.get('delta') or {}).get('content'), doc.get('usage')
            if not finished:
                raise ValueError('truncated-stream')


async def answer(pool, kind, prompts, fallback, ip_key=None, *, settings, reserve, relay, timeout):
    """Yield (text, replace, fallback_reason); final frame on all ordinary failures."""
    audit_id = usage = None
    reason = 'interrupted'
    config = settings()
    try:
        if config is None:
            reason = 'unconfigured'
        elif (audit_id := await reserve(pool, kind, ip_key)) is None:
            reason = 'budget'
        else:
            output = ''
            stream = relay(prompts, kind == 'chat', config)
            deadline = asyncio.get_running_loop().time() + timeout
            try:
                while True:
                    try:
                        text, tokens = await asyncio.wait_for(anext(stream), max(0, deadline - asyncio.get_running_loop().time()))
                    except StopAsyncIteration:
                        break
                    if isinstance(tokens, dict):
                        usage = tokens
                    if text:
                        if not isinstance(text, str) or len(output) + len(text) > 4000:
                            raise ValueError('invalid-output')
                        output += text
                        if kind == 'chat':
                            yield text, False, None
            finally:
                await stream.aclose()
            if not output.strip():
                raise ValueError('empty-output')
            if kind != 'chat':
                output = output.strip()
                sentences = re.findall(r'[^。！？]+[。！？]?', output)
                if len(output) > 400 or not re.search('[一-鿿]', output) or len(sentences) not in (range(2,5) if kind == 'briefing' else range(1,2)):
                    raise ValueError('invalid-output')
            reason = 'ok'
    except (TimeoutError, asyncio.TimeoutError, httpx.TimeoutException):
        reason = 'timeout'
    except Exception as exc:
        reason = 'failure'
        log.warning('Director %s failed: %s', kind, type(exc).__name__)
    finally:
        try:
            await asyncio.shield(audit(pool, kind, audit_id, reason, usage))
        except Exception as exc:
            log.warning('Director audit write failed: %s', type(exc).__name__)
    if reason != 'ok':
        yield fallback, True, reason
    elif kind != 'chat':
        yield output, False, None


async def usage_today(pool):
    return [dict(r) for r in await pool.fetch('''SELECT kind,count(*) FILTER(WHERE attempted) calls,
        count(*) FILTER(WHERE fallback) fallbacks, sum(prompt_tokens) prompt_tokens, sum(completion_tokens) completion_tokens,
        count(*) FILTER(WHERE attempted AND (prompt_tokens IS NULL OR completion_tokens IS NULL)) AS usage_unknown
        FROM npc_ai_audit WHERE started_at >= date_trunc('day', now() AT TIME ZONE 'Asia/Shanghai') AT TIME ZONE 'Asia/Shanghai'
        GROUP BY kind ORDER BY kind''')]
