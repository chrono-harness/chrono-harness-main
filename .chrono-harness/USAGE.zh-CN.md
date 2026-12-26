# chrono-harness-main 使用说明

[English](USAGE.md) · [仓库接入](#接入与选版) · [验证](#检查与查询) · [磁盘维护](#本地检查的磁盘占用)

本仓是整个 Chrono Harness 项目的开发入口。开发需求默认按整个项目处理，具体改动和验收按 [组件归属](../README.zh-CN.md#组件归属) 在负责仓完成。

开发分支为 `dev`，正式分支为 `main`。本仓选装 `cache`、`ci`、`diagnostics`、`distribution`、`harness`、`host-bootstrap`、`host-release`、`inputs`、`instructions`、`judge-ci`、`judge-cost`、`judge-filemap`、`judge-mixed`、`judge-projects`、`registration`、`judge-routes`、`judge-workflow`、`pr`、`test-git`、`worktree`、`verus`。

[组织协作规范](https://github.com/chrono-harness/chrono-harness-instructions/blob/dev/docs/contributing.zh-CN.md)

## 接入与选版

首次检出运行 `mise trust` 和 `mise run harness-setup`。[模板答案](template-answers.yml)和[安装请求](installer/request.json)为清单中的 21 个命令（包括 `chrono-harness`）统一选择 `stable`。每次安装时，安装器会逐项解析最新公开正式版。本地和 CI 安装时间不同时，请核对当次保存的版本和摘要。独立安装的 `chrono-spec` 由 mise 配方固定。固定配方读取 [.config/mise/conf.d/chrono-harness.toml](../.config/mise/conf.d/chrono-harness.toml)。模板答案 `tool_versions` 可以为每个工具选择 stable、preview 或精确标签。临时运行 `CHRONO_TOOL_CHANNEL=preview mise run harness-setup` 会为已选组织工具安装各自最新测试版，也可以把 `preview` 换成 `stable` 或精确的 `v` 标签。再次运行普通安装即可恢复本仓选择。CI 通过 `.chrono-harness/ci/bootstrap.sh` 调用同一安装器。各分支、标签和 detached HEAD 使用相同规则。动态选版的版本和两平台 SHA-256 保存在 `.chrono-harness/state/tool-selection/versions.toml`，mise 从检出中的 `.config/mise/conf.d/selected-chrono-harness.toml` 读取下载配置。

英文根指南见 [CLAUDE.md](../CLAUDE.md)，中文对照见 [CLAUDE.zh-CN.md](../CLAUDE.zh-CN.md)。刷新根指南使用 `mise run harness-setup`。`.chrono-harness/rules.json` 可用 `all` 配合 `exclude`，或 `only` 配合 `include` 逐项选择规则 ID，`off` 关闭继承。

## 检查与查询

在有提交的开发分支上运行 `mise run harness-check`。本地和 GitHub Actions 都由登记的原生检查读取固定基线和候选提交。指南、规则选择和安装等输入会选中 `test:host-installation`，其中登记了业务命令 `chrono-instructions rules --host-root .`。结果和操作回执保存在 `.chrono-harness/state/`。

添加项目文件时，在 [FILEMAP.json](FILEMAP.json) 登记路径、负责方和直接依赖，在 [projects.json](projects.json) 登记原生检查执行的操作。未登记的新文件会导致检查失败。

维护者在本仓运行 `mise exec -- chrono-spec list` 浏览能力，运行 `mise run spec-check` 核对本仓目录与固定产品索引。mise 在本机平台安装独立产品仓的固定发行资产，按登记的 SHA-256 核对下载。查询、发布记录与证明由 [chrono-harness-spec](https://github.com/chrono-harness/chrono-harness-spec) 维护。[目录和图查询](../spec/graph.zh-CN.md) · [版本记录](../spec/versions.zh-CN.md)

执行 PR 操作时，按返回的提醒跟进相关事项。用 `mise exec -- chrono-pr pr-status --pr NUMBER --head-sha SHA` 查询 GitHub。

### 比对下载的单元报告

从已安装工具的主检出或登记一致的受管工作树运行。确保 `gh` 能读取目标运行。将以下三个值替换为待查仓库、运行号和汇总尝试号。

```sh
CHRONO_TRACE_REPOSITORY=chrono-harness/chrono-harness-ci \
CHRONO_TRACE_RUN=51555152660 CHRONO_TRACE_ATTEMPT=1 \
mise exec -- chrono-worktree use --operation trace.acceptance
```

在协调主检出的回执中找到 `managed_process_original.path`，打开该目录里的 `stdout`。核实进程已结束、退出码、仓库、运行和尝试号。分别查看 `status`、`diagnostics`、各单元的 `report_bytes_equal` 和汇总判定。生产工件缺失时命令仍可能退出 0。报告相同只能证明两份内容一致。需要保留的结论和唯一证据应单独交接并核实可读。

Worktree 每次在 `operation-runs/` 下分配新目录。CI 查询正常返回时释放自己的下载。已有维护在连续空闲满六小时且保留期结束后接手遗留目录，失败和中断保留 24 小时。分别核对 `artifact_directory.handoff` 和后续生产者的处置回执。未登记的历史下载仍由原所有者处理。启用范围维护的宿主修改清理政策后，要核实新摘要并按下方说明重装范围。

## 同步主检出

使用 Chrono Worktree v0.1.37 时，在任务开始和交接时，从主检出或关联检出的根目录运行 `mise exec -- chrono-worktree sync-default --host-root .`。从远端分支成功创建工作树时，`start` 已核对默认分支。`finish` 成功释放使用租约后也会同步，`--artifacts-only` 除外。同一次事件已有同步结果时，直接读取该结果。

Worktree 读取主检出已提交的[远端配置](worktree.json)，核对 `origin` 公布的默认分支和提交。主检出干净、空闲且本地默认分支可用时，才能切回并快进。即使退出码为 0，也要看 `default_branch_sync.status` 和 `reason`。遇到 `skipped` 时，保留现场并查看原因。同步后回读主检出分支和提交，与远端核对，并确认任务检出的 HEAD 没变。

Chrono PR v0.3.0 使用现有 gh 凭据直接核实 GitHub 状态，无需接入标准输入。本地 `pr-merge-watch` 确认 PR 合入 GitHub 当前默认分支后，可以请求同步。运行在 CI 中、宿主未登记 Worktree、已禁用同步或远端与仓库不匹配时，都会跳过同步。合并已确认时，即使同步失败也可退出 0，须分别核对两项结果。

## 本地检查的磁盘占用

在本地主检出执行 `mise run harness-setup` 时，安装器会用已提交的[固定版本](maintenance-worker.toml)登记两小时一次的维护。CI 和关联检出不安装服务。`CHRONO_WORKTREE_TIMER=off mise run harness-setup` 只跳过这次安装，已登记的服务会继续运行。需要停用时，在该仓运行 `mise exec -- chrono-worktree host-maintenance-uninstall --host-root . --label-prefix chrono.worktree`。

用 `mise exec -- chrono-worktree status` 查看登记和使用保护。关联工作树按[空闲策略](cleanup.json)连续六小时无活动后，由下一次成功维护先保全再回收。仍有受保护原件、正在使用或身份未知的检出会继续保留。只能通过已登记的使用租约识别只读访问。

### 把其他检出纳入定时盘点

在可信的主检出运行 `mise run harness-setup` 时，将 `CHRONO_WORKTREE_SCOPE` 设为本机维护人员控制的范围文件绝对路径。首次安装未设置时沿用单仓定时维护。先只做发现，把示例路径替换成项目专用的物理目录。

```json
{"schema":"chrono-worktree-scope/v1","roots":["/work/project"],"owners":[]}
```

所有者列表为空时只盘点并发布回执。要授权清理，逐一登记可信主检出，包括需要维护的入口主检出，并把对应的关联树位置纳入范围。按 [Worktree 登记合同](https://github.com/chrono-harness/chrono-harness-worktree/issues/413) 填写目录身份及策略摘要。本机路径和设备身份保存在仓库外。同一远端不能证明检出可信。

采用本仓[保留策略](retention.json)的主检出可选用[维护请求](maintain-checks.json)中的 `expire_local_check_slots`，并通过 `expire_collection_baselines` 处理中断的采集目录。两项选择只对该主检出生效。检查本轮 `maintenance_scope`、每个所有者的原始回执及未完成的计量，用相同方法复测剩余占用。

现有 Git 工作树若在扫描范围外，会阻断该所有者。仅有历史登记越界时，所有者在回执的 `worktree_status.namespace_issues` 中报告缺口。本轮仍不完整，依赖这些登记的回收会推迟。可从 `producer_drains` 检查独立执行的操作，再打开其引用的回执，逐目录核实处置结果。保留尚未查明的登记和原件。

对已核实且未登记的外部 Git 挂接，可在范围顶层设置 `"read_only_companions":true`。已安装的执行器核对范围摘要。若仅有这类缺口，`maintenance_scope.managed_success` 可以为真，`complete` 仍为假。核对 `owners[].inventory.read_only_companions` 与原清单。不带摘要运行时，覆盖不完整仍报告失败。两种模式均执行已授权的维护，都不会导入外部检出。

若工作树和 Git 关联均已消失，按 [Worktree 范围维护指南](https://github.com/chrono-harness/chrono-harness-worktree/blob/v0.3.1/README.zh-CN.md)在该所有者的 `historical_absences` 中填写精确绝对路径和原始账本的 SHA-256。省略 `retire_registration` 时只观察。在单项设为 `true` 可将核实过的登记转交历史保管。核对 `historical-retirement`、`retired` 或 `already-retired` 动作和 `handoff.path` 对应摘要。原任务的失败或未知状态继续保留。中断后按原选项恢复，保留支持已核销登记的执行器。新任务另用新地址。

重装时保留同一份范围文件。更改范围或退回单仓维护前，先用上面的卸载命令移除当前服务，再按新选择运行安装任务。核对生效范围和下一轮定时回执。

### 恢复工作树与维护检查结果

恢复分支位于本地 `retained/` 下。根据维护回执的 `source_preservation` 读取原提交 `original_ref`、暂存区 `index_ref` 和工作区 `retained_ref`。只在新的空目录中按[示例仓恢复步骤](https://github.com/chrono-harness/chrono-harness-example/blob/4f6083cd8f3e1ee8147cf6ff7ed9ef2041fd7d55/README.zh-CN.md#L50)还原，核对 `git status`、两组差异和未跟踪文件。原开发分支保持不变。

`mise run harness-setup` 只在缺少策略时初始化 [保留登记](retention.json)。本仓按产生时间给已登记的检查原件和诊断保留 24 小时。需要长期使用的结果应在窗口内送达持久存储并核实接收方可读。

要自动处理已完整交接的关联树中的过期报告，在范围的所有者项设置 `"expire_linked_check_slots":[".chrono-harness/state/collection/check.json"]`。在 `complete_inventory` 中查看各来源的 `local_check_slots`，再查后续处置回执。成功槽位释放后，其他保留文件或未声明文件仍可能阻止回收检出。

从 `held_cache_roots` 查看因仍有登记原件而推迟处置的目录。独立目录可在同一轮回收。若槽位报告 `not-established`，保留现场并核对原因。Git 查询耗尽文件描述符时，结果仍为未知。再次维护前先核实已安装的 Runner 版本。

诊断记录需要独立保管时，使用 [Runner 交接协议](https://github.com/chrono-harness/chrono-harness-runner/blob/v0.3.1/README.zh-CN.md)。在源检出启动受信 Runner，保持 `check-handoff` 会话，接收方按代次在独立物理目录中按原相对路径保存槽、报告和全部密封成员。核对字节，在新位置读出原失败并切换读者。确认原读者均已退出且保留期已满后，保存并提交精确的 `release-preserved` 请求。中断后先核实结果，再按原请求恢复。保留原失败状态，单独核实后续源回收。

在产生这些原件的检出运行 `mise run harness-maintain-checks`。Runner 读取 [维护请求](maintain-checks.json)，核对成功报告 `.chrono-harness/state/collection/check.json` 的引用、读者及交接义务，再处理到期对象。检查输出中的记账错误、保护原因和实际删除字节。退出成功且删除量为零时，仍要区分正在使用、保留未到期和声明失配。物理余量以目标卷实测为准，APFS 共享块不能按副本长度相加。

保留时间只决定资格。未接入调度的检出要通过上述命令触发维护。历史下载、独立克隆和未登记原件仍交给原生产者。删除关联检出前核对 Git 公共目录、租约、唯一提交和失败现场，尤其不要把存放其他仓库的 `.git` 目录当成缓存。

## 本仓验证

[README.zh-CN.md](../README.zh-CN.md) 提供项目接入步骤、组件开发入口和历史发行链接。工具实现及发布在对应工具仓进行。
