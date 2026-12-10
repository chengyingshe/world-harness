# world-harness 接入 skill

1. 定义五段 DomainPack（地图、活动、数值、经济、文案），用 `load_domain_pack` 校验。
2. 派生 `NPCHarness`，只实现活动、目的地、完成、需求衰减、相遇、经济和人设钩子；不要覆盖固定 tick、移动、快照和提交顺序。
3. 用 `create_app` 装配双时钟宿主、快照适配器和 SSE；账号、积分、访问统计、部署由预留接入点提供。
4. 认知在 tick 外生成，tick 只读计划；窗口短于两个量子时必须使用到达登记。随机使用域/稳定键。
5. 为 demo 锁 fixture 与参考轨迹，运行轨迹、性能、B+C、双 pytest 门禁；新数值先以仿真验证，预算只能调小。

钩子决策：数据差异放 DomainPack，行为差异放子类，跨游戏机制才改包。常见坑：窗口-量子不对齐、到达未登记、把 LLM 放进 tick、预算调大、demo 绕过公开 EconomyPlugin。
