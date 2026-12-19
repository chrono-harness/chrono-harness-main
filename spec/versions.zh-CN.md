# 查询规格的发行版本

[English](versions.md) · [SPEC 目录与依赖图](graph.zh-CN.md)

在入口仓安装工具后运行下列命令。`chrono-spec` 读取固定的目录，通过 GitHub CLI 用现有账号查询公开发行、标签和 Git 对象。

| 要查什么 | 命令 | 如何核对 |
| --- | --- | --- |
| chrono-pr v0.1.22 有哪些变化？ | `mise exec -- chrono-spec release pr v0.1.22` | 核对该版本发行记录中的变更、标签指向的实际提交和证据链接。 |
| 哪些发行版本改动了 `pr/run-watch`？ | `mise exec -- chrono-spec versions pr/run-watch` | 将计划中的变更与已发布的新增、修订、修复及移除记录分开看。 |

每个标签标记一次变化。要判断某项行为是否仍然适用，先核对后续修订和移除记录，再确认使用方实际采用的版本。

交付行、标签和历史版本规则见工具仓的[版本查询合同](https://github.com/chrono-harness/chrono-harness-spec/blob/dev/docs/versions.md)。使用 v0.1.8 时可直接核对[该版合同](https://github.com/chrono-harness/chrono-harness-spec/blob/v0.1.8/docs/versions.md)。
