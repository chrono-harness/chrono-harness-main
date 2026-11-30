# 查询 SPEC 依赖

在入口仓中运行以下命令。需要 Python 3.9 或更新版本，在线读取 GitHub 时需要能读取相关仓库的 `gh`。把入口仓检出到同一提交，即可取得这次发布的索引和本仓规范。

```sh
python3 spec/query.py show judge-filemap/scenario-001
python3 spec/query.py needs judge-mixed/scenario-016
python3 spec/query.py impact judge-filemap/issue-19
python3 spec/query.py check
```

`show` 从负责仓读取完整条款及其来源。`needs` 列出该条款验收的直接和间接前置项。`impact` 反向列出依赖它的条款，供变更者逐项核对。两类查询的 `related` 都按前置项优先排列，`edges` 的每对 ID 依次是使用方和前置项。`check` 输出仓库、条款和边的数量。结构或依赖错误写到标准错误并退出 2，成功输出 JSON 并退出 0。

## 登记条款和依赖

每个负责仓在 `spec/catalog.json` 写入格式版本 `schema: 1`、GitHub 仓库全名、`requirements` 和 `deliveries`。条款的 `id` 由仓库简称和本仓稳定名称组成，用斜杠连接。开发者在原条款上维护标题、可观察的行为和前置 ID。一次依赖只登记在使用方的 `requires` 中。每个目标须在唯一的负责仓定义。环、重复 ID、重边和缺失目标会使整图检查失败。历史要求与现行验收范围可从条款的来源或证据追溯。

产品仓合入后，在入口仓的 `spec/sources.json` 将该仓固定到包含新目录的完整 Git 提交。在同一索引变更中更新需要一起交付的仓库引用，运行 `check` 确认所有新增、移除或替换的边都能解析。入口仓自己的条款与索引来自同一检出。读取单项或前置链时只取涉及的仓库；计算全图和反向影响时读取索引中的所有仓库。

若本地已有登记提交，可使用 `--checkouts DIR`。把各产品的 Git 检出放在 `DIR/<仓库简称>`，如 `DIR/judge-filemap`。查询从这些仓的固定 Git 对象读取，当前工作分支和未提交编辑不会改变结果。

```sh
python3 spec/query.py --checkouts /path/to/checkouts check
```

首次迁移将原 SPEC 分到负责仓。导入行的 `origin` 是固定原文的一对行号，首尾都计入。`text` 保留原条款，`scope` 说明已知的现行差异，`evidence` 指向原始验收；场景 ID 中的三位数字沿用原矩阵编号。例如 `python3 spec/query.py show judge-filemap/scenario-001 | jq -r '.requirement.text'` 可以直接读第一项的原文。[固定 SPEC](https://github.com/ChronoAIProject/chrono-harness/blob/f619e1c48f332429e53f30cddc5ab77dff048bdb/SPEC.md) · [93 项归属索引](https://github.com/chrono-harness/chrono-harness-main/issues/15#issuecomment-7216802916)

本查询功能也登记为 `main/spec-tracking`。运行 `python3 spec/query.py versions main/spec-tracking` 可核对它的目标版本和实际发布状态。[入口仓版本计划](https://github.com/chrono-harness/chrono-harness-main/milestone/4) · [版本查询](versions.md)
