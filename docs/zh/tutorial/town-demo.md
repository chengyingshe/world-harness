# 教程：town 示例

town demo 位于 `examples/town/`，是一个小型宿主接入。`town_pack()` 加载 `domain_pack.json`，创建六名通用居民，并返回不可变的 `TownPack` 配置。`VillagerHarness` 通过公共钩子实现活动、目的地、完成事件、能量衰减、相遇和经济系统。

运行：

```bash
PYTHONPATH=src:. python -m examples.town
```

输出是包含居民、事件和简报的 JSON。相同代码和 seed 会产生相同结果。要提供宿主页面：

```bash
PYTHONPATH=src:. python -m uvicorn examples.town.app:create_town_app --factory --port 8000
```

结合本页阅读 `examples/town/villagers.py`：它展示了领域策略如何留在适配器中，而 harness 保持顺序和持久化规则不变。
