# 核心概念

## 确定性的时间与 tick

`WorldClock` 根据纪元、零日期、速率和 `phase_for_hour` 推导游戏时间；它不依赖宿主调用 tick 的频率。`TickEngine.pipeline` 按传入顺序运行 handler。tick 应消费准备好的只读计划，而不是调用外部认知服务。

## 快照与往返

快照是通过 `TickContext` 传递、由宿主持有的状态。`MemorySnapshotStore` 适合测试和示例；生产宿主可以提供适配器。在应用 tick 后保存快照，再将其加载到新的 context 中验证往返一致性。

## 事件

handler 将事件字典追加到 `ctx.events`。宿主决定如何持久化和发布事件。`EventBus` 发布 JSON，但不会把领域反应嵌入引擎。

## RNG 域

`RngService.stream(domain, key)` 创建隔离且确定性的 `random.Random`；`roll` 提供稳定的 SHA-256 整数。应使用有语义且稳定的 domain/key 值，而不是全局随机性。

## 注册表墓碑

注册表跟踪新 ID、未解析缺口、待处理非活动记录和已删除记录。`filter_candidates` 会移除已删除的元数据并去重候选项；墓碑可以阻止被移除的记录悄悄返回。

## 提交不变量

`NPCHarness` 固定 tick、移动、协调、快照保存和发布顺序。子类实现领域钩子，但不得覆盖固定操作。
