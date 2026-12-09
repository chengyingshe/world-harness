"""Read injected daily plans, using the host's existing plan provider on misses."""


async def load_plans(agent_ids, existing, generate):
    plans = {}
    for aid in agent_ids:
        row = existing.get(aid)
        if (row and row['source'] == 'rules' and len(row['plan']) == 12
                and row['usage'].get('rulesVersion') == '1.11.0'):
            plans[aid] = row['plan']
        else:
            plans[aid] = (await generate(aid))['plan']
    return plans
