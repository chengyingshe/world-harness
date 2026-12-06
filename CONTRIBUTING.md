# Contributing to world-harness

感谢参与。world-harness 是从 doodle-zoo 运行时提取的零依赖内核，贡献需守住三条硬线：

1. **零依赖**：只使用 Python 标准库；外部客户端（Redis/Postgres 等）以鸭子类型注入。
2. **无宿主语义**：内核代码不得出现具体游戏的概念（物种、地图名、文案）；策略一律由宿主注入。
3. **确定性**：任何改动不得改变相同输入下的输出轨迹；随机性只能经宿主种子字符串派生。

## 开发流程

```bash
python -m pytest tests/ -q   # 提交前必须全绿
```

- 寻路/启发式类改动须附逐值等价测试（随机地图路径对照）。
- 命名使用领域中立词汇（agent / entity / sector），不用宿主词汇。
- 提交信息用祈使句说明机制变化，例如 `Reuse ordered passable neighbors in the A star search`。

## 报告问题

用 Issue 模板报告缺陷或提出建议；涉及轨迹分歧的报告请附最小复现（种子、地图、期望与实际路径）。
