# chrono-harness-main 使用说明

本仓是 Chrono Harness 用户与开发者的入口，维护项目接入步骤、组件索引和历史发行链接。

开发分支为 `dev`，正式分支为 `main`。本仓选装 `cache`、`ci`、`distribution`、`harness`、`host-bootstrap`、`host-release`、`inputs`、`instructions`、`judge-ci`、`judge-cost`、`judge-filemap`、`judge-mixed`、`judge-projects`、`registration`、`judge-routes`、`judge-workflow`、`pr`、`test-git`、`worktree`、`verus`。

[本仓默认开发流程](../docs/contributing.md#本仓默认开发流程)

[组织协作规范](https://github.com/chrono-harness/chrono-harness-instructions/blob/dev/docs/contributing.md)

首次检出运行 `mise trust` 和 `mise run harness-setup`。本仓默认安装策略为 `pinned`。固定配方读取 [.config/mise/conf.d/chrono-harness.toml](../.config/mise/conf.d/chrono-harness.toml)。模板答案 `tool_versions` 可以为每个工具选择 stable、preview 或精确标签。临时运行 `CHRONO_TOOL_CHANNEL=preview mise run harness-setup` 会为已选组织工具安装各自最新测试版，也可以把 `preview` 换成 `stable` 或精确的 `v` 标签。再次运行普通安装即可恢复本仓选择。CI 使用 `sh .chrono-harness/install-tools.sh`，支持相同设置。各分支、标签和 detached HEAD 使用相同规则。动态选版的版本和两平台 SHA-256 保存在 `.chrono-harness/state/tool-selection/versions.toml`，mise 从检出中的 `.config/mise/conf.d/selected-chrono-harness.toml` 读取下载配置。

刷新根指南使用 `mise run harness-setup`。`.chrono-harness/rules.json` 可用 `all` 配合 `exclude`，或 `only` 配合 `include` 逐项选择规则 ID，`off` 关闭继承。

业务检查使用 `mise run harness-check`。

开始和交接时用 `mise exec -- chrono-pr pr-reminders` 查看本地提醒，需要恢复某个 PR 时用 `mise exec -- chrono-pr pr-status --pr NUMBER --head-sha SHA` 核对固定 head。等待结果时使用 [GitHub 完成事件](../docs/project-principles.md#进度怎样让人看明白)。

## 本仓验证

[README.md](../README.md) 提供项目接入步骤、组件开发入口和历史发行链接。运行 `mise run harness-check` 读取本仓接纳的上游规则。工具实现及发布在对应工具仓进行。
