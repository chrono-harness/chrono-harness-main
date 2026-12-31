# Chrono Harness

[English](README.md) · [接入项目](#在自己的项目中使用) · [组件归属](#组件归属) · [贡献流程](#从-issue-到正式版) · [排查 CI](#一次-pr-的检查结果从哪里来) · [磁盘与恢复](#产物放在哪里)

Chrono Harness 的目标是构建支持多个 agent 协作开发的 Harness。参与同一 Issue 的 agent 在讨论区说明各自接手的工作，按验收清单记录结果，接手者可以从 Issue 找到对应的 PR 和检查记录。

本仓是整个 Chrono Harness 项目的开发入口。在这里提出开发需求时，默认范围是整个项目。按组件归属到负责仓实现和验收，跨仓目标在本仓路线图跟踪。[组件归属](#组件归属) · [贡献指南](docs/contributing.zh-CN.md)

在产品仓的 `spec/catalog.json` 维护每项能力的行为、验收和依赖。在本仓运行 `mise exec -- chrono-spec list pr` 可浏览 chrono-pr 的能力；用 `mise exec -- chrono-spec show pr/run-watch` 阅读其中一项。[SPEC 协议与使用示例](spec/graph.zh-CN.md) · [版本管理与发布](spec/versions.zh-CN.md)

多个 agent 交接时，可以在宿主登记已确认的行为、验收条件或接口文件。开始改动前先查基线的 `contract_freeze`，保留冻结目标，继续修改实现。[冻结契约的接入条件与示例](spec/graph.zh-CN.md#冻结契约)

**[项目路线图与进度](https://github.com/chrono-harness/chrono-harness-main/issues/15)** · 查看本轮目标、已验收场景、当前工作和下一步。

在入口仓工作时，先读[本仓手册](.chrono-harness/USAGE.zh-CN.md)和[中文条款](spec/catalog.zh-CN.json)。第一次参与开发，可以从一个小问题读起：一份报告写完，谁会打开它？[项目的长期取舍](docs/project-principles.zh-CN.md)

## 在自己的项目中使用

### 新建仓库

在 GitHub 点击 **Use this template → Create a new repository** 创建新仓库。克隆新仓库并安装 mise 后，在仓库根目录运行以下命令。绿色模板的默认分支 `main` 从正式版通道安装默认组件。[从绿色模板创建仓库](https://github.com/chrono-harness/chrono-harness-template/generate)

```sh
mise trust
mise run harness-setup
```

本次安装需要体验测试版时，将第二条命令换成 `CHRONO_TOOL_CHANNEL=preview mise run harness-setup`。下次运行普通安装命令会重新采用仓库保存的选择。绿色模板已在 macOS arm64 和 Linux x86_64 验收全部 20 个产品的首装和重装，也已在 macOS 实测跨发行原地升级。[最新正式模板](https://github.com/chrono-harness/chrono-harness-template/releases/latest) · [双平台安装](https://github.com/chrono-harness/chrono-harness-template/issues/97#issuecomment-7177407911) · [原地升级](https://github.com/chrono-harness/chrono-harness-template/issues/97#issuecomment-7178130764)

模板在 `.chrono-harness/config.json` 的 `registries.filemap` 中指定机器读取的 `.chrono-harness/FILEMAP.json`。维护者可以在根表旁放入 `filemap.project.json` 等匹配 `filemap.*.json` 的文件。每份 JSON 含一个 `files` 数组，按文件名顺序接到根表的文件行之后。用 `chrono-judge-registration filemap .chrono-harness/FILEMAP.json` 可直接查看当前目录的结果。部分下游另用 `FILEMAP.md` 说明业务职责。要核对本仓启用了哪些检查，请查看登记路径和 PR 或推送产生的检查结果。[绿色模板的登记入口](https://github.com/chrono-harness/chrono-harness-template/blob/main/.chrono-harness/config.json) · [逐文件登记](https://github.com/chrono-harness/chrono-harness-template/blob/main/.chrono-harness/FILEMAP.json)

### 已有仓库

已有项目可以直接使用 Copier。准备好 Git、uv 和 mise，在项目根目录执行以下命令。Copier 会询问 GitHub 仓库名并记录所选模板版本。默认安装各工具的已发布命令、Rust 和 Verus。按空格可以取消本项目用不到的选项，也可以全部取消。

```sh
uvx --from copier==9.19.1 copier copy --prereleases gh:chrono-harness/chrono-harness-copier .
mise trust
mise run harness-setup
```

已有项目使用 Copier 的默认选项时安装配方固定的版本。任意分支和直接检出的提交都可通过 `CHRONO_TOOL_CHANNEL` 为本次安装选择 `stable`、`preview` 或完整发行标签。每个选中的组织工具都需要有对应的公开发行。

逐工具选版需要 Copier 模板 v0.1.34 或更新版。已采用旧模板的项目先更新模板。要混合使用多个版本，可在 Copier 中设置 `tool_install_channels=preview`，并为 `tool_versions` 填写 `{"chrono-pr":"stable","chrono-diagnostics":"v0.1.0"}`。这样 `chrono-pr` 跟随最新正式版，`chrono-diagnostics` 固定在指定标签，其余已选工具跟随最新测试版。本次命令的 `CHRONO_TOOL_CHANNEL` 优先于这些选择。运行 `mise current` 查看实际安装版本，再从根目录的 `AGENTS.md` 或 `CLAUDE.md` 开始工作。[绿色模板的完整命令](https://github.com/chrono-harness/chrono-harness-template/blob/dev/.chrono-harness/USAGE.md#保存各工具的版本选择) · [Copier 选装与更新](https://github.com/chrono-harness/chrono-harness-copier)

### 生成一份技能指南

运行 `mise current` 查看所用模板选定的工具。[默认接入进度](https://github.com/chrono-harness/chrono-harness-main/issues/402)分别列出 Copier 和模板的采用版本。Linux x86_64 和 macOS arm64 用户也可以单独下载 [chrono-skills v0.1.1](https://github.com/chrono-harness/chrono-harness-skills/releases/tag/v0.1.1)。核对发布摘要后，将可执行文件、Verus 及其配套的 Rust 工具链放到 PATH 中。

把[评审示例](https://github.com/chrono-harness/chrono-harness-skills/tree/ef644524ac8444d3064f562fc8b78801459bf63a/examples/review)复制到 `review/`，检查 Rust 源码并确认可信后运行以下命令。

```sh
chrono-skills generate review
chrono-skills check review
```

[产品规范](https://github.com/chrono-harness/chrono-harness-skills/blob/ef644524ac8444d3064f562fc8b78801459bf63a/spec/catalog.json)列出从 `judge-registration/rust-function-contracts` 到 `skills/decide`、`skills/project`、`skills/check` 的前置关系。[Verus 验证策略](https://github.com/chrono-harness/chrono-harness-skills/blob/ef644524ac8444d3064f562fc8b78801459bf63a/README.md#evidence-and-limits)，宿主提供事实和授权。逐字相同无法证明用户同意过某项操作，也无法预言 agent 会怎样执行。

### 复现已经过双平台检查的一组正式版

需要和同事使用相同版本时，可以检出下面的固定模板。它选定 20 个产品的 21 个命令，包括 `chrono-ci v0.1.31`、`chrono-judge-routes v0.1.15`、`chrono-pr v0.1.33` 和 `chrono-worktree v0.1.29`。在新目录中运行以下命令，可在 macOS arm64 或 Linux x86_64 安装这组工具，查看实际版本，再运行模板自身的检查。

```sh
git clone https://github.com/chrono-harness/chrono-harness-template.git
cd chrono-harness-template
git checkout --detach 1b91934f02ae6774b0b34ec1af14a21b0ed9d409
mise trust
mise run harness-setup
mise current
sh .chrono-harness/check-template-host.sh chrono-harness/chrono-harness-template main "$(mise which chrono-pr)"
```

固定模板中的 `tool_versions` 列出所有命令和精确版本。已有项目可在 Copier 的同名选项中为已选工具填写这些标签。公开安装件的 SHA-256、Ubuntu 和 macOS 的实际安装与宿主检查可从验收记录核对。[完整版本选择](https://github.com/chrono-harness/chrono-harness-template/blob/1b91934f02ae6774b0b34ec1af14a21b0ed9d409/.chrono-harness/template-answers.yml) · [Ubuntu 和 macOS 安装验收](https://github.com/chrono-harness/chrono-harness-template/issues/231) · [v1.2.0 的历史组合](https://github.com/chrono-harness/chrono-harness-main/releases/tag/v1.2.0)

### 项目依赖与 GitHub Actions 的自动更新

使用 `daily` 的仓库由 Dependabot 在工作日检查更新。judge-ci 的 Cargo 依赖和 Copier 的 GitHub Actions 改用每天执行的 cron，因此周末也能发现更新。更新 PR 默认在必需检查通过后自动合入 `dev`。从绿色模板新建的仓库默认检查 Actions。接入自己的项目时，在 Copier 的 `dependabot_updates` 中选择包管理器、目录和检查频率，并在 GitHub 开启 **Allow auto-merge**、为目标分支设置必需的 PR 检查。设置 `dependabot_auto_merge: false` 可保留更新 PR 并自行合并。harness 工具在安装时按上文选择的通道或固定版本解析。[模板配置与关闭方法](https://github.com/chrono-harness/chrono-harness-template/blob/dev/.chrono-harness/USAGE.md#依赖更新) · [组织各仓的实际运行记录](https://github.com/chrono-harness/chrono-harness-main/issues/50) · [GitHub 的检查频率说明](https://docs.github.com/en/code-security/reference/supply-chain-security/dependabot-options-reference#interval)

绿色模板仓和 example 的宿主检查通过完整提交 SHA 使用正式版 `chrono-pr`。组件的发布作业在自己的仓库更新安装 Action，固定 Linux x86_64 和 macOS arm64 资产的 SHA-256。各使用仓的 Dependabot 扫描自己的工作流，并在本仓提交升级 PR。CI 使用该提交记录的配方，重跑同一提交仍安装相同文件。[模板自己的升级 PR](https://github.com/chrono-harness/chrono-harness-template/pull/126) · [示例仓自己的升级 PR](https://github.com/chrono-harness/chrono-harness-example/pull/683)

通过 GitHub 模板新建仓库时，GitHub 会复制当时的工作流和 Dependabot 配置。已有仓库可以使用 Copier 更新生成文件，或把固定安装 Action 接到自己的 CI 入口。Copier v0.1.61 起，生成常规检查时可以通过 `check_component_actions` 选出该检查实际执行的 Chrono 命令。生成的工作流以完整 SHA 引用每个安装 Action，并给每个组件登记独立的 Dependabot 更新组。当地开发继续由 mise 读取宿主的安装选择。[Copier v0.1.61](https://github.com/chrono-harness/chrono-harness-copier/releases/tag/v0.1.61) · [入口仓的生成配置](https://github.com/chrono-harness/chrono-harness-main/pull/109)

发布新组件后，Dependabot 依照使用仓的扫描频率和冷却期提出升级。启用 GitHub 工作流锁文件的仓库还需要锁定本仓复合 Action 引用的间接依赖。Inputs 已在现役快照检查中验证固定 Action 安装和锁文件。[Inputs 的落地检查](https://github.com/chrono-harness/chrono-harness-inputs/actions/runs/46637399648) · [GitHub 工作流锁文件](https://docs.github.com/en/actions/how-tos/secure-your-work/lock-workflow-dependencies) · [组织接入和逐仓清单](https://github.com/chrono-harness/chrono-harness-main/issues/102)

## 开发组件

按下表找到负责该功能的仓库，从其默认分支 `dev` 单独检出。根指南给出本仓的安装和验证命令，修改也向该仓的 `dev` 提 PR。各工具仓单独发布发行包，`main` 分支用于正式版。要查看业务项目怎样接入并运行 CI，可以从 Python 示例的工作流开始。[业务示例](https://github.com/chrono-harness/chrono-harness-example)

## 从 Issue 到正式版

各产品从 `dev` 发布 `vX.Y.Z-alpha.N` 测试版，将验收通过的同一提交晋升到 `main` 后发布 `vX.Y.Z` 正式版。开发者按 SemVer 选版，用 Conventional Commits 命名提交与 PR。工作分支示例、晋升步骤及真实组合版的核验命令见[项目开发与发行约定](docs/contributing.zh-CN.md#开发与发行分支)。

在负责产品的仓库开 Issue。仓库的 **Issues → Milestones** 显示目标版本和仍开放的事项。跨仓目标可以将各产品自己的 Issue 登记为子事项，GitHub 会从它们的实际开关状态计算进度。[Copier 路线图](https://github.com/chrono-harness/chrono-harness-copier/issues/6) · [chrono-pr 发行试点](https://github.com/chrono-harness/chrono-harness-pr/issues/5)

**下游自主升级（冻结决策）**。发布方根据本仓检查和已公开的预览决定是否晋升。每个使用方自行决定是否升级、升级时间和目标版本。上游不向下游派发升级任务，不代开采用 PR，也不要求下游升级或回传结果。下游可以保留当前版本，或通过自己选用的更新策略跟进。[长期约定](docs/project-principles.zh-CN.md#谁决定下游是否升级) · [决策记录](https://github.com/chrono-harness/chrono-harness-main/issues/274)

```text
产品仓 Issue（使用方、验收项、目标版本）
  |
  v
贡献者从 dev 开分支 --> PR 检查通过 --> 合入 dev
                                         |
                                         v
                            核对合并 SHA 对应的 push 检查
                                         |
                                         v
发布者选取通过检查的提交，打 vX.Y.Z-alpha.N 标签并公开预发行
  |
  v
发布方核对本仓检查、已公开的预览标签、固定提交和适用的产物摘要
  |
  +-- 失败 --> 在产品 Issue 留下输入与原结果
  |              +--> 修复合入 dev --> 发布下一个预览，重新验收
  |
  +-- 通过 --> 将同一提交晋升 main --> 打 vX.Y.Z，公开正式版
                                         |
                                         v
                          里程碑中的事项均已完成时关闭里程碑
```

例如，组合版 `v1.1.0-alpha.1` 和 `v1.1.0` 的标签都指向 `27daacd`。打开两个 Release，可以核对预发行标记、正式版附带的双平台安装记录，以及两份 `selection.json` 的 SHA-256。模板的路线图工作流用本仓版本计划和 GitHub Releases 更新里程碑。[组合预览](https://github.com/chrono-harness/chrono-harness-main/releases/tag/v1.1.0-alpha.1) · [正式版与安装记录](https://github.com/chrono-harness/chrono-harness-main/releases/tag/v1.1.0) · [复核命令](docs/contributing.zh-CN.md#核对一次组合版晋升)

### 在 GitHub 上识别参与工作的 agent

打开 Issue 或 PR，用署名行里的 `session` 定位原会话。Codex 直接记录 `CODEX_THREAD_ID`，可用 `codex resume <session>` 恢复。只有运行时未提供会话 ID 时才生成一次 UUIDv4。子会话用 `parent` 指向直接父会话。同一项工作下，多个会话共用 `task`，每个事件单独编号。

新会话开始时，先[定位已安装的程序](CLAUDE.zh-CN.md#collaborationgithub-agent-identity)，再运行 `chrono-instructions machine`。若 PATH 命中 mise 的命令代理，用 `MISE_OFFLINE=1 mise --no-config where http:chrono-instructions` 查找安装目录，再用绝对路径调用程序。保持仓库原有的信任状态。首次回复显示一次公开机器名。失败时说明错误，机器名保留未知。

工具优先读取 `~/.chrono-harness/machine` 的一行别名，例如 `build-a`。缺少文件时，Rust 程序用系统主机名的 SHA-256 摘要生成四个以连字符连接的单词。它不查询网络，也不输出原主机名或 IP。相同主机名会得到同一个名称，改主机名后结果可能改变。要长期固定或区分同名设备，请为每台设备设置不同的公开别名。

本机普通事件通过 `event-format` 生成，输入省略 `machine`，输出与预览相同。代发或重送沿用原值，另一台机器上的子 Agent 为新事件读取自己的名称。下面的命令从 GitHub 正文中读回机器名和会话 ID。

```sh
gh api "repos/$OWNER/$REPO/pulls/$NUMBER" |
  jq -j .body | mise exec -- chrono-instructions event-read
```

需要识别受保护的 agent 时，使用支持 v5 的 `chrono-instructions`，把 GitHub API 返回的**完整原对象**交给读取器。接收方用自己登记的公钥把稳定身份 `principal` 与机器 `machine` 绑定。两个 bot 账号可以代表同一身份，同一账号在两台机器上也会得到各自的机器标识。每台机器上的会话由 `session` 区分。

```sh
gh api "repos/$OWNER/$REPO/pulls/$NUMBER" |
  mise exec -- chrono-instructions event-read --trust "$TRUSTED_BINDINGS"
```

受保护操作只采用成功验签且符合预期的身份。原对象作者、组织关系和实际操作凭据的权限须分别核实。运行 `chrono-instructions event-regex` 可查看已安装工具支持写出的普通事件版本。

事件写法、字段、正则和历史版本由[指令库的 GitHub 工作事件规范](https://github.com/chrono-harness/chrono-harness-instructions/blob/dev/README.md#github-工作事件)维护。宿主在 `.chrono-harness/rules.json` 选用规则，运行 `mise run harness-setup` 后可从根指南直接阅读所选正文。

## 仓库如何配合

新项目和已有项目从两条路径取得同一套接入文件。业务仓和工具仓都可以成为宿主。图中仓库名省略了 `chrono-harness-` 前缀。

```text
copier 仓维护 copier.yml 和模板文件
  |
  +-- 生成接入文件 --> template 仓的 main 分支
  |                     +-- 新项目点 Use this template --> GitHub 复制到新宿主
  |
  +-- 已有项目运行 copier copy / update --> 按所选工具渲染到该宿主

宿主仓运行 mise run harness-setup
  |
  +-- 安装工具
  |     宿主的安装配方 --> 选定各工具的发行版本和当前平台的 SHA-256
  |     各工具仓的 Release --> mise 安装对应平台的命令 --> 校验可执行文件
  |
  +-- 同步指南 (选用 chrono-instructions 时)
        instructions 仓发布的规则正文 --------------+
                                                    +--> sync-rules
        .chrono-harness/rules.json 选择的规则 ID ---+        |
                                                             v
                                                  写入 CLAUDE.md 的生成块
        宿主开发者打开 AGENTS.md --> 链接到 CLAUDE.md，阅读规则和本地说明
```

模板的根指南和使用说明都链接回本入口。以绿色模板为例，可以从它提交的答案查到 Copier 来源和所选工具，再从宿主的安装任务核对下载与规则同步的顺序。[绿色模板的选项](https://github.com/chrono-harness/chrono-harness-template/blob/1b91934f02ae6774b0b34ec1af14a21b0ed9d409/.chrono-harness/template-answers.yml) · [本仓安装任务](.config/mise/conf.d/chrono-harness.toml)

### 工具和证明的依赖在哪里改

Copier 的 `copier.yml` 按选装项登记需要安装的命令。更新上游安装依赖时改这一份表。宿主用 Copier 更新并提交自己的选项。在任意分支或直接检出提交时，`stable` 和 `preview` 都在每次安装时解析。要固定单个工具，在 `tool_versions` 中填写该工具的精确发行标签。Rust 和 Verus 使用依赖表中配套的版本。例如只选 `verus` 会装入配套的 Rust 和 Verus，同时选 `judge-ci` 会合并这两项所需的工具。新项目从绿色模板按钮取得已生成的文件。[上游依赖表](https://github.com/chrono-harness/chrono-harness-copier/blob/v0.1.34/copier.yml) · [独立示例的升级](https://github.com/chrono-harness/chrono-harness-example/pull/125)

产品仓负责本仓的包依赖和验证。runner 的六个包共用仓库根的 `Cargo.toml` 和 `Cargo.lock`。修改共用依赖时在 `[workspace.dependencies]` 改一次，原生构建、原生测试和 cargo-verus 使用同一解析结果。登记证明的包和目标后，bootstrap 收取各目标的原始报告、编译器依赖记录及库。其他仓经公开发行和协议调用 runner 与 bootstrap。[runner 的 Cargo workspace](https://github.com/chrono-harness/chrono-harness-runner/blob/98cbe243227e8cabb958d1dbebb207241972ea21/Cargo.toml) · [共享证明包验收](https://github.com/chrono-harness/chrono-harness-host-bootstrap/issues/20#issuecomment-7133353314) · [组织形式化覆盖](https://github.com/chrono-harness/chrono-harness-judge-projects/issues/23)

### 一次 PR 的检查结果从哪里来

在 Python 示例仓打开 PR 后，可以沿 GitHub Actions 的 `detect`、单元作业、`Example / aggregate` 三处记录核对结果。两个单元各有一个选择开关，可以同时运行。[示例工作流](https://github.com/chrono-harness/chrono-harness-example/blob/1c5f98e72f964b9fd2a19bad18de55ecaadc6a74/.github/workflows/chrono-ci.yml) · [单元与产物目录登记](https://github.com/chrono-harness/chrono-harness-example/blob/1c5f98e72f964b9fd2a19bad18de55ecaadc6a74/.chrono-harness/ci/units.json)

```text
PR 合并候选 + 基线提交 + 宿主的单元登记
  |
  v
chrono-ci detect
  |
  +-- unit_example 为 true --> chrono-harness check --unit example
  |                             产物目录 .chrono-harness/state/example/
  +-- unit_harness 为 true --> chrono-harness check --unit harness
  |                             产物目录 .chrono-harness/state/harness/
  +-- 开关为 false ---------> 对应作业跳过
  |
  |   每个选中的作业上传本次运行和尝试的原件。目录没有文件时上传报错。
  |
  v
Example / aggregate（即使上游失败也运行）
  +-- 读 detect 的选取结果和两个单元作业的状态
  +-- 取本次选中单元上传的原件
  |
  v
chrono-harness check --collect
  +-- 所需原件与回执核验通过，单元检查成功 --> PR 汇总通过
  +-- 所需原件缺失、校验失败或单元检查失败 --> PR 汇总失败
```

要追查某个单元的失败，可在一天保留期内打开该次运行上传的单元原件。单元内的 CI 判官从 FILEMAP 读取影响范围，从 registration 读取两个提交各自的测试绑定，再向 routes 取得执行计划，由 projects 执行并返回逐项回执。[CI 判官的已安装工具接口](https://github.com/chrono-harness/chrono-harness-judge-ci/blob/2611c5f34b261b783c56d837a6d2d7a1a335136f/README.md)

### 文件变更与判官报告

示例仓用一次 `message.txt` 变更验收 FILEMAP、cost 和 mixed。下面沿这次变更读取影响报告和成本报告。两份报告都绑定同一对 Git 提交。[原始变更与三种拒绝结果](https://github.com/chrono-harness/chrono-harness-example/pull/41) · [mixed 升级与回退验收](https://github.com/chrono-harness/chrono-harness-example/pull/42)

```text
固定输入：基线提交与候选提交，两者相差一次 message.txt 修改
  |
  v
FILEMAP 读取两端登记与变更路径
  |
  v
影响报告（message.txt 选中 test:example）
  +-- 供 cost 读取 --> 成本报告（本例成本未测，保留 Git 观察记录）
  |                      |
  |                      v
  +-------------------> mixed 核对两份报告的来源与变更路径
                          +-- 两份报告与本次变更相符 --> 接受本例产品变更
                          +-- 缺成本报告、绑定过期或漏掉变更路径 --> 报错
```

在执行计划中，routes 负责校验并发上限、优先顺序及计划身份。projects 从已安装的 routes 查询计划，按上限并行运行操作，避开共享资源与重叠的输出路径。宿主分别固定这两个工具的发行。[示例执行与回退](https://github.com/chrono-harness/chrono-harness-example/pull/43)

## 独立构建与发行

组织上轮审计核对了 25 个仓库、41 份 Cargo 清单，跨仓生产源码依赖从 50 条减至 0 条。工具通过各自的发行包、公开命令和版本化输入输出协作。[固定版本源码审计](https://github.com/chrono-harness/chrono-harness-runner/issues/1#issuecomment-7122055493) · [下游采用验收](https://github.com/chrono-harness/chrono-harness-runner/issues/1#issuecomment-7122569983)

```text
runner 仓 PR #52 (JSON 读取行为)
  |
  +-- 本仓 Cargo.lock --> 构建 chrono-harness，运行原生测试和 Verus 证明
  |
  v
runner Release v0.1.0-alpha.24
  |  Linux x86_64 与 macOS arm64 可执行文件、SHA256SUMS
  |
  +-- 版本切换验收 (其他工具固定)
  |     alpha.23 -- 升级 --> alpha.24 -- 回退 --> alpha.23 -- 再升级 --> alpha.24
  |     每轮把原件和篡改件交给七个判官 --> 接受原件，拒绝篡改件
  |
  +-- example 仓 PR #91
        宿主安装配方 --> 仅更新 runner 版本和两平台摘要
        安装 alpha.24 --> judge-evidence-v1 收到重复 Unicode 键 --> 返回诊断
        PR 合入 dev --> 该提交的宿主 CI 通过
```

迁移验收要求产品在入口仓缺席时仍可独立交付，宿主能固定其他工具，单独安装、使用和回退该产品。示例仓采用 runner alpha.24 时，Copier 的默认版本仍为 alpha.23。[runner 的双平台资产](https://github.com/chrono-harness/chrono-harness-runner/releases/tag/v0.1.0-alpha.24) · [示例的安装配方变更](https://github.com/chrono-harness/chrono-harness-example/pull/91/files) · [示例落地检查](https://github.com/chrono-harness/chrono-harness-example/actions/runs/45330355630)

## 产物放在哪里

源码、工具选择和规则选择保存在 Git，mise 的工具安装目录在工作树外。下面沿示例宿主的一份检查报告追踪它由谁读取、何时可以回收。图中的 24 小时是该宿主给失败原件登记的诊断窗口。[示例宿主的保留与维护配置](https://github.com/chrono-harness/chrono-harness-example/blob/d2b64f871ed82740460cc6af66c950a9c9313be0/README.md#本地任务工作树)

```text
任务工作树内的检查程序写入失败原件
  |
  +-- 维护者在诊断窗口内读取
  |     +-- 仍需长期使用 --> 转存到 Git 或宿主指定的持久存储，核对副本
  |
  +-- 原件留在登记目录，受宿主保留策略保护

业务操作结束 --> 套接字事件 --+
每两小时 -----> 系统定时器 ---+--> 整机文件锁
chrono-worktree maintain -----+     |
                                    v
                           项目锁与目标租约
                                    |
                                    v
                        核对目标、窗口、使用租约与源码保全
                                    |
                   +----------------+----------------+
                   v                                 v
           窗口内或仍受保护                  到期且满足其余回收条件
           保留，报告当前阻碍                回收登记对象，记录处置结果
```

`chrono-pr` 每次远端查询都读取 GitHub。它在本地记录本工作树中由自己打开的 PR。查到关闭或合并时移除提醒，每次使用命令也会清除创建满 30 天的提醒。[PR 工具](https://github.com/chrono-harness/chrono-harness-pr#readme)

本仓的 `pr-open`、`pr-status` 和 `pr-watch` 在 GitHub 确认当前提交有合并冲突时立即退出，退出码为 1。需要继续查看必需检查时，在本次命令加 `--allow-conflict`。例如 `mise exec -- chrono-pr pr-status --pr "$pr" --head-sha "$head_sha" --allow-conflict` 会保留冲突状态，并按 CI 结果返回。

采用[两小时定时维护](https://github.com/chrono-harness/chrono-harness-worktree/issues/389)的主检出在登录会话中由 launchd 或 systemd 唤醒。不同项目和独立克隆的清理先取得同一个系统根目录上的文件锁，再取得本项目和各目标的租约。业务操作仍能并行。这个锁覆盖共享同一个系统根目录的参与进程，无法协调具有独立根目录的容器或绕过协议的程序。

工作树的空闲窗口为六小时。首次纳管从可靠观察开始计时，之后还要核对工作区文件、Git 索引、HEAD 和活跃使用者。举例来说，昨晚创建的工作树在今天 10 点编辑过，最早到 16 点才有资格回收。实际释放取决于下一次成功维护，机器休眠、锁竞争、保全失败和诊断保留都可能推迟它。主检出及未纳管的工作树不会被自动认领。

回收前，维护程序把原提交、独有历史、暂存内容和当前源码保存到本地恢复分支，读回核对后再移除检出。恢复时从维护回执查看各个引用。原开发分支不会被推进，也不会自动推送远端。不能保全的忽略文件会阻止整树移除。需要离机备份的工作仍应单独交付。

临时文件按生产者登记的专属任务目录回收。任务成功、交接完毕且最后一名读者退出后可立即释放。遗留目录要核对内部活动及六小时窗口。诊断和检查原件继续遵循各自的保留策略。维护不会扫描系统临时目录认领其他应用的文件。[整机维护路线图与验收](https://github.com/chrono-harness/chrono-harness-main/issues/284)

示例仓已采用 [Worktree v0.1.36](https://github.com/chrono-harness/chrono-harness-example/pull/877)。系统定时器直接调用维护入口，即使没有业务事件也能维护。macOS 与 Ubuntu 的隔离演练分别缩短触发间隔和空闲窗口，核实三轮定时、原分支不变、暂存区和工作区恢复及服务卸载。[示例安装说明](https://github.com/chrono-harness/chrono-harness-example/blob/4f6083cd8f3e1ee8147cf6ff7ed9ef2041fd7d55/README.md) · [双平台验收](https://github.com/chrono-harness/chrono-harness-example/actions/runs/49828018054)

示例启用文件日志时，worktree 调用宿主安装的 `chrono-diagnostics expire-logs-v1`。该命令按日志策略回收过期文件，并向维护进程返回删除数量、占用或具体的失败路径。macOS 和 Ubuntu 均用已发布的 runner 写入日志、用独立发行完成了回收与错误验收。[双平台运行](https://github.com/chrono-harness/chrono-harness-example/actions/runs/45243841345) · [示例采用](https://github.com/chrono-harness/chrono-harness-example/pull/38)

## 组件归属

[入口仓](https://github.com/chrono-harness/chrono-harness-main)维护跨仓索引。[Copier](https://github.com/chrono-harness/chrono-harness-copier) 维护模板源，[绿色模板](https://github.com/chrono-harness/chrono-harness-template)供新建仓库使用，[示例仓](https://github.com/chrono-harness/chrono-harness-example)验证真实宿主的使用过程。

| 仓库 | 职责 |
| --- | --- |
| [chrono-harness-runner](https://github.com/chrono-harness/chrono-harness-runner) | 执行检查、管理子进程、发布检查报告，维护标识符校验及其证明 |
| [chrono-harness-diagnostics](https://github.com/chrono-harness/chrono-harness-diagnostics) | 结构化错误和滚动日志 |
| [chrono-harness-test-git](https://github.com/chrono-harness/chrono-harness-test-git) | 供组件测试使用的 Git 命令替身 |
| [chrono-harness-spec](https://github.com/chrono-harness/chrono-harness-spec) | 查询固定产品目录、依赖图和发行记录 |
| [chrono-harness-pr](https://github.com/chrono-harness/chrono-harness-pr) | 读取及操作绑定指定提交的 GitHub PR |
| [chrono-harness-cache](https://github.com/chrono-harness/chrono-harness-cache) | 计划、恢复和封存缓存 |
| [chrono-harness-instructions](https://github.com/chrono-harness/chrono-harness-instructions) | 生成宿主指南并提供默认规则和许可 |
| [chrono-harness-skills](https://github.com/chrono-harness/chrono-harness-skills) | 用 Verus 验证 Rust 策略，生成 SKILL.md 并检查内容偏差 |
| [chrono-harness-distribution](https://github.com/chrono-harness/chrono-harness-distribution) | 打包、组合、校验及安装平台发布物 |
| [chrono-harness-judge-registration](https://github.com/chrono-harness/chrono-harness-judge-registration) | 验证登记、执行方法和输入合同 |
| [chrono-harness-judge-mixed](https://github.com/chrono-harness/chrono-harness-judge-mixed) | 识别规则和产品的混合变更 |
| [chrono-harness-judge-filemap](https://github.com/chrono-harness/chrono-harness-judge-filemap) | 根据登记图计算变更影响和必须运行的测试 |
| [chrono-harness-judge-routes](https://github.com/chrono-harness/chrono-harness-judge-routes) | 将测试义务解析为已登记的方法与工具 |
| [chrono-harness-judge-cost](https://github.com/chrono-harness/chrono-harness-judge-cost) | 比较变更前后的声明成本 |
| [chrono-harness-judge-projects](https://github.com/chrono-harness/chrono-harness-judge-projects) | 执行选定项目的构建和测试并核验回执 |
| [chrono-harness-judge-workflow](https://github.com/chrono-harness/chrono-harness-judge-workflow) | 判断分支、集成证据与退役条件 |
| [chrono-harness-inputs](https://github.com/chrono-harness/chrono-harness-inputs) | 从固定版本读取检查输入 |
| [chrono-harness-judge-ci](https://github.com/chrono-harness/chrono-harness-judge-ci) | 核对启动产物的消费关系、执行单元的原始结果并汇总 CI 状态 |
| [chrono-harness-ci](https://github.com/chrono-harness/chrono-harness-ci) | 生成宿主 CI 工作流并计算执行范围 |
| [chrono-harness-worktree](https://github.com/chrono-harness/chrono-harness-worktree) | 创建、管理与清理任务工作树 |
| [chrono-harness-host-bootstrap](https://github.com/chrono-harness/chrono-harness-host-bootstrap) | 按配方准备宿主工具 |
| [chrono-harness-host-release](https://github.com/chrono-harness/chrono-harness-host-release) | 构建和发布宿主平台包 |

标识符的现役实现、测试和证明归 runner 维护。需要复现旧版本时，可以读取 identifiers 仓库保留的固定提交。[标识符迁移说明](https://github.com/chrono-harness/chrono-harness-identifiers)

各生产组件在自己的产品仓维护源码、专属测试和适用的 Verus 检查。当前入口见上方组件索引。

## 历史发行

[组合预览版 v0.1.0-alpha.1](https://github.com/chrono-harness/chrono-harness-main/releases/tag/v0.1.0-alpha.1) 保有原来的两平台二进制、清单与校验值。新项目和现有项目都可以采用仓库模板。
