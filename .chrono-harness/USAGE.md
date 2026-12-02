# chrono-harness-main 使用说明

本仓是整个 Chrono Harness 项目的开发入口。开发需求默认按整个项目处理，具体改动和验收按 [组件归属](../README.md#组件归属) 在负责仓完成。

开发分支为 `dev`，正式分支为 `main`。本仓选装 `cache`、`ci`、`diagnostics`、`distribution`、`harness`、`host-bootstrap`、`host-release`、`inputs`、`instructions`、`judge-ci`、`judge-cost`、`judge-filemap`、`judge-mixed`、`judge-projects`、`registration`、`judge-routes`、`judge-workflow`、`pr`、`test-git`、`worktree`、`verus`。

[组织协作规范](https://github.com/chrono-harness/chrono-harness-instructions/blob/dev/docs/contributing.md)

首次检出运行 `mise trust` 和 `mise run harness-setup`。本仓默认从 `stable` 安装组织工具，本次首次接入用 `tool_versions` 固定 `chrono-judge-ci` 为 `v0.1.19`。固定配方读取 [.config/mise/conf.d/chrono-harness.toml](../.config/mise/conf.d/chrono-harness.toml)。模板答案 `tool_versions` 可以为每个工具选择 stable、preview 或精确标签。临时运行 `CHRONO_TOOL_CHANNEL=preview mise run harness-setup` 会为已选组织工具安装各自最新测试版，也可以把 `preview` 换成 `stable` 或精确的 `v` 标签。再次运行普通安装即可恢复本仓选择。CI 通过 `.chrono-harness/ci/bootstrap.sh` 调用同一安装器。各分支、标签和 detached HEAD 使用相同规则。动态选版的版本和两平台 SHA-256 保存在 `.chrono-harness/state/tool-selection/versions.toml`，mise 从检出中的 `.config/mise/conf.d/selected-chrono-harness.toml` 读取下载配置。

刷新根指南使用 `mise run harness-setup`。`.chrono-harness/rules.json` 可用 `all` 配合 `exclude`，或 `only` 配合 `include` 逐项选择规则 ID，`off` 关闭继承。

在有提交的开发分支上运行 `mise run harness-check`。本地和 GitHub Actions 都由登记的原生检查读取固定基线和候选提交。指南、规则选择和安装等输入会选中 `test:host-installation`，其中登记了业务命令 `chrono-instructions rules --host-root .`。结果和操作回执保存在 `.chrono-harness/state/`。

添加项目文件时，在 [FILEMAP.json](FILEMAP.json) 登记路径、负责方和直接依赖，在 [projects.json](projects.json) 登记原生检查执行的操作。未登记的新文件会导致检查失败。

改动 SPEC 目录、跨仓索引或查询程序时，运行 `mise run spec-check`。它使用 Python 3.9 或更新版本、GitHub CLI 及现有的公开仓读取权限，先执行查询的行为测试，再验证索引列出的固定目录和全部前置依赖。返回非零时按输出中的仓库、提交或条款定位错误。

原生 SPEC 计划中的 `verify.spec-entrypoints` 用 Verus 对照实际工作流和 mise 配方的固定写法，核验触发范围、只读权限和命令顺序。GitHub Actions 与 mise 分别解释配置。此证明覆盖两份配方，Python 查询和测试的行为证据来自 `test.spec`。

Product SPEC 工作流还运行 `mise run spec-release-native-check`。该任务用宿主已选的 Rust 和 Verus 构建 `verify.spec-release-destination` 登记的 C ABI 库，在固定的 `main v1.2.0` 输入上观察原查询命令收到的原生返回值。编译器报告、依赖文件、库、查询输出和观察记录写入 `.chrono-harness/state/spec-release/`。Actions 保留 7 天。

本地安装已登记的编译器后，可对包含该发行提交的完整检出运行同一任务，再将 `CHRONO_SPEC_RELEASE_RECEIPT` 指向输出里的 `producer.json`，用原来的 `python3 spec/query.py release main v1.2.0` 命令查询。保留回执与同目录的 `libspec_release.so`，并从可信的检查原件取得两者。查询不会下载或编译库。常规查询无需该设置，草稿、计划及迁移前的历史记录也无需读回执。

这项验收覆盖公开标签已解码目录中的行去向。行的解析、GitHub 读取、反查和 Python 测试文件仍各有验证义务。宿主观察记录取自实际 `ctypes` 返回，经 Product SPEC 工作流保留。原生 runner 的候选编译器回执与宿主观察记录仍需在固定 Linux 候选上分别核对。

用 `mise exec -- chrono-pr pr-reminders` 查看本地提醒，再运行 `mise exec -- chrono-pr pr-status --pr NUMBER --head-sha SHA` 查询 GitHub。

## 本仓验证

[README.md](../README.md) 提供项目接入步骤、组件开发入口和历史发行链接。工具实现及发布在对应工具仓进行。
