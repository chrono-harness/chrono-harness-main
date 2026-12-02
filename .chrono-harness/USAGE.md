# chrono-harness-main 使用说明

本仓是整个 Chrono Harness 项目的开发入口。开发需求默认按整个项目处理，具体改动和验收按 [组件归属](../README.md#组件归属) 在负责仓完成。

开发分支为 `dev`，正式分支为 `main`。本仓选装 `cache`、`ci`、`diagnostics`、`distribution`、`harness`、`host-bootstrap`、`host-release`、`inputs`、`instructions`、`judge-ci`、`judge-cost`、`judge-filemap`、`judge-mixed`、`judge-projects`、`registration`、`judge-routes`、`judge-workflow`、`pr`、`test-git`、`worktree`、`verus`。

[组织协作规范](https://github.com/chrono-harness/chrono-harness-instructions/blob/dev/docs/contributing.md)

首次检出运行 `mise trust` 和 `mise run harness-setup`。本仓默认从 `stable` 安装组织工具，本次首次接入用 `tool_versions` 固定 `chrono-judge-ci` 为 `v0.1.19`。SPEC 的编译与消费使用 Runner `v0.1.33-alpha.1`、Judge Projects `v0.1.18-alpha.1` 和 Judge Routes `v0.1.13-alpha.1`。固定配方读取 [.config/mise/conf.d/chrono-harness.toml](../.config/mise/conf.d/chrono-harness.toml)。模板答案 `tool_versions` 可以为每个工具选择 stable、preview 或精确标签。临时运行 `CHRONO_TOOL_CHANNEL=preview mise run harness-setup` 会为已选组织工具安装各自最新测试版，也可以把 `preview` 换成 `stable` 或精确的 `v` 标签。再次运行普通安装即可恢复本仓选择。CI 通过 `.chrono-harness/ci/bootstrap.sh` 调用同一安装器。各分支、标签和 detached HEAD 使用相同规则。动态选版的版本和两平台 SHA-256 保存在 `.chrono-harness/state/tool-selection/versions.toml`，mise 从检出中的 `.config/mise/conf.d/selected-chrono-harness.toml` 读取下载配置。

刷新根指南使用 `mise run harness-setup`。`.chrono-harness/rules.json` 可用 `all` 配合 `exclude`，或 `only` 配合 `include` 逐项选择规则 ID，`off` 关闭继承。

在有提交的开发分支上运行 `mise run harness-check`。本地和 GitHub Actions 都由登记的原生检查读取固定基线和候选提交。指南、规则选择和安装等输入会选中 `test:host-installation`，其中登记了业务命令 `chrono-instructions rules --host-root .`。结果和操作回执保存在 `.chrono-harness/state/`。

添加项目文件时，在 [FILEMAP.json](FILEMAP.json) 登记路径、负责方和直接依赖，在 [projects.json](projects.json) 登记原生检查执行的操作。未登记的新文件会导致检查失败。

改动 SPEC 目录、跨仓索引或查询程序时，运行 `mise run spec-check`。它使用 Python 3.9 或更新版本、GitHub CLI 及现有的公开仓读取权限，先执行查询的行为测试，再验证索引列出的固定目录和全部前置依赖。返回非零时按输出中的仓库、提交或条款定位错误。

原生 SPEC 计划中的 `verify.spec-entrypoints` 用 Verus 对照实际工作流和 mise 配方的固定写法，核验触发范围、只读权限和命令顺序。GitHub Actions 与 mise 分别解释配置。此证明覆盖两份配方，Python 查询和测试的行为证据来自 `test.spec`。

Product SPEC 工作流使用已登记的 Verus 命令和 runner 的 `retained-artifacts-v1` 执行一次 `verify.spec-release-destination`。`mise run spec-release-native-check` 在同一次运行中核验原报告、依赖文件及库摘要，并用固定的 `main v1.2.0` 回放观察普通查询实际收到的 C ABI 返回值。Actions 保留原报告、依赖、库和观察结果 7 天。宿主 `mise run harness-setup` 安装工具和刷新规则后，用同一任务的 `--install-only` 模式部署库。已有工具的本地宿主也可直接运行该任务。

普通 `python3 spec/query.py release main v1.2.0` 自动读取当前检出的 `.chrono-harness/state/spec-release/installed/producer.json`。该文件由宿主原子替换，包含原库字节、SHA-256、编译器、依赖记录和调用源码身份。更新源码后重新运行安装。已有 runner 安装绑定的宿主及已部署库的检出，回执缺失、内容替换或源码摘要不匹配时，公开标签目录的非空行查询退出 2。未安装工具和库的检出仍可直接查询。查询进程无需安装编译器、调用 mise 或下载库。

安装目录沿用宿主对本地可执行文件的信任。宿主应只从本次已核验的生产原件部署回执。

本地成功安装会替换上一份回执，安装模式在保留原库、依赖和编译器报告后清理当次目录。完整回放和失败原件保存在 `.chrono-harness/state/spec-release/` 下本次打印的目录，确认已无使用方后可清理。重试会分配新目录。

安装后的 `list PRODUCT`、`show`、`needs`、`impact` 和 `check` 调用同一个库，逐字节检查能力 ID 的产品和能力名。一次图查询只加载一次库。Product SPEC 对五类前缀的每种输入字节核对 1,280 个原生返回值，再用普通 `show` 查询一个有效 ID 和一个无效 ID，记录实际调用与库摘要。裸检出继续使用原有 Python 正则语法。

上述验收覆盖公开标签已解码目录中的行去向，以及现役图查询中的 ID 语法。原生图检查核对每个前置节点的输出次序，要求每条边从较高的位置指向较低的位置。缺失节点和受环阻塞的节点各返回独立状态。目录解码、GitHub 读取、发行查询、Python 调用及测试文件仍各有验证义务。原生 Harness 收集已登记 Verus 操作与 Product SPEC 的原件来自同一生产方法。Judge Routes 将同一计划目录传给编译器和观察操作。Judge Projects 保留编译出的共享库与依赖文件，等该计划的消费操作结束后按结果回收。Product SPEC 的独立运行使用宿主自己的执行目录。原生 Harness 的 Python 验证分类仍待解决。

用 `mise exec -- chrono-pr pr-reminders` 查看本地提醒，再运行 `mise exec -- chrono-pr pr-status --pr NUMBER --head-sha SHA` 查询 GitHub。

## 本仓验证

[README.md](../README.md) 提供项目接入步骤、组件开发入口和历史发行链接。工具实现及发布在对应工具仓进行。
