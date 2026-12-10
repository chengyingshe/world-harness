# DomainPack 与接入指南

## 五段 schema

`map` 是对象，包含正整数 `width`、`height` 和对象 `places`；`activities` 是非空字符串数组（或带非空 `key` 的对象数组）；`values` 是数值配置且数值不使用布尔值；`economy` 必须有对象 `items`、`recipes`；`copy` 是字符串到字符串的对象。用 `load_domain_pack` 校验，错误路径会定位到具体字段，所有非法输入统一抛出 `DomainPackError`。

## 钩子清单与不变量

子类实现：`activities`、`choose_activity`、`destination`、`complete_activity`、`needs_decay`、`on_encounter`、`economy`、`persona_factory`。基类固定 `tick`、`advance_paths`、快照方法和提交顺序，不得覆盖。移动推进路径后登记 arrival、保存并发布；窗口至少两个决策量子，短窗口必须使用 arrival registration；认知在 tick 外生成并作为只读计划注入；预算只能调小；随机必须使用稳定 domain/key。

## 经济与宿主

交易、初始余额、库存和制作使用公开 `EconomyEngine`/`EconomyPlugin` 接口。宿主通过 `create_app` 的 lifespan 装配独立决策与移动时钟，`/events` 提供 SSE，`/snapshot` 提供快照，`/healthz` 不依赖认知。快照适配器可选内存、Redis、Postgres；账号、积分、访问统计和部署通过 `HostConfig.integrations` 注入。

## 闸门套件

安装 `python -m pip install -e '.[host]'`，运行 `pytest -q`；用 `tools/check-baseline.py` 做 fixture 与参考轨迹逐字节比对；随后记录性能、B+C 双种子参与/产出带，并用 Python 3.12 容器执行 pytest。宿主缺包时使用项目容器，不修改生产代码绕过测试。`tools/` 中的命令均应记录原始 stdout、stderr、exit code 和 XML/JSON 结果。
