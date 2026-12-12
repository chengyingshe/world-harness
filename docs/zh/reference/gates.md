# 门禁

在仓库根目录运行测试套件和基线助手：

```bash
pytest -q
python tools/check-baseline.py --help
PYTHONPATH=src:. python -m examples.town > town.json
```

`tools/check-baseline.py` 逐 tick 比较 fixture/reference 轨迹，也可以运行性能检查。验收时保留 stdout、stderr、退出码以及 XML/JSON 产物。检查变更时将确定性示例运行两次；输入相同就必须产生相同输出。可选依赖应放在宿主或文档环境中，不能放入核心运行时依赖列表。
