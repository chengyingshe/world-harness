# 快速开始

以下命令均从仓库根目录运行。需要 Python 3.12 或更高版本。

## 安装与运行

```bash
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e '.[host]'
PYTHONPATH=src:. python examples/minimal_world.py
PYTHONPATH=src:. python -m examples.town
```

最小示例运行五个 tick 两次，并断言轨迹哈希一致。town 示例输出确定性的 JSON，并演示居民、事件和交易。

## 运行宿主模板

```bash
PYTHONPATH=src:. python -m uvicorn examples.town.app:create_town_app --factory --port 8000
```

打开 `http://127.0.0.1:8000/`。宿主提供 `/healthz`、`/api/overview`、`/snapshot` 和 SSE `/events` 流。

## 加载 DomainPack

```python
from world_harness.host.domain import load_domain_pack

pack = load_domain_pack("examples/town/domain_pack.json")
print(pack.map, pack.activities)
```

DomainPack 包含 `map`、`activities`、`values`、`economy` 和 `copy` 五个部分。输入无效时会抛出带字段路径的 `DomainPackError`。

## 验证

```bash
pytest -q
python tools/check-baseline.py --help
PYTHONPATH=src:. python -m examples.town > town.json
```

将认知放在固定 tick 之外，使用稳定的 RNG domain/key 对，并保持 harness 提交顺序。钩子和不变量见 [NPCHarness 教程](tutorial/npc-harness.md)。
