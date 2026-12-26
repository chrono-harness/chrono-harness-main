# 在 chrono-harness 组织贡献

[English](contributing.md) · [项目原则](project-principles.zh-CN.md) · [组件归属](../README.zh-CN.md#组件归属)

新建 PR 时默认使用[英文模板](../.github/PULL_REQUEST_TEMPLATE.md)。在新建 PR 的网址中加入查询参数 `template=PULL_REQUEST_TEMPLATE.zh-CN.md` 即可选择[中文模板](../.github/PULL_REQUEST_TEMPLATE/PULL_REQUEST_TEMPLATE.zh-CN.md)。

先到负责这项行为的仓库，读该仓的 `AGENTS.md`，确认选用的规则、目标分支和检查命令。指令库的[共用贡献约定](https://github.com/chrono-harness/chrono-harness-instructions/blob/dev/docs/contributing.md)维护 Issue 分类、工作分支正则、提交与拉取请求（PR）标题的写法。

[安排事项](#事项归属和排期) · [开发与发行](#开发与发行分支) · [复核组合版](#核对一次组合版晋升) · [复核删除](#首次接入检查后怎样复核跨版本删除) · [更新路线图](#更新组织路线图)

## 事项归属和排期

产品事项在负责仓建立。跨仓目标在入口仓的路线图关联各产品的 Issue，由各仓实现和验收。子事项说明工作范围。在正文中写清哪些工作必须等到另一项交付后才能开始。

分派任务时，写清每项交付可以验证的结果。若两项改动必须一起验证，说明分开后哪项验证会失败。分支按每次交付分别选择。例如，[事项 #348](https://github.com/chrono-harness/chrono-harness-main/issues/348#issuecomment-8066925928) 把[可以独立采用的一项目录更新](https://github.com/chrono-harness/chrono-harness-main/pull/349)拆到 `feature/`，在 `integration/` 上联合验证[读取器和它要读取的快照](https://github.com/chrono-harness/chrono-harness-main/pull/351)。

若路线图写着「所有 PR 都用 integration」，先核实哪条约束适用于本次交付。遵守用户的明确要求和宿主保护。若这句话只是沿用了父任务的选择，在认领留言中说明拆分依据，按本次改动选分支。若范围扩大到需要集成，先保留原有工作和失败证据，再将相关改动转到新建的集成分支。

1. 新功能、工程任务和路线图使用[提出改进](../.github/ISSUE_TEMPLATE/enhancement.zh-CN.yml)表单，缺陷修复使用[报告缺陷](../.github/ISSUE_TEMPLATE/bug.zh-CN.yml)表单。网页表单自带主标签。通过 CLI 或 API 创建时，使用相同的 `enhancement` 或 `bug` 标签。
2. 每个研发 Issue 的正文至少写一个 `- [ ]` 任务项。每项对应一个可观察的验收结果。三种入口都用这个格式。路线图各项可以链接负责仓的 Issue 或验收结果。
3. 用 GitHub Milestone 排期。路线图中 P0 表示当前故障或交付阻塞，P1 表示缺少的能力，P2 表示依赖上游交付的验收。
4. 每个 agent 接手时在 Issue 留言说明分工。逐项核实后，在原正文勾选对应项。有待验项时写清剩余条件和下一位接手人。全部通过后附上证据，确认 Issue 已按「已完成」关闭。

发布工作流按运行 ID 管理 `release-failure` 事项。保留正文首个运行标记，供工作流定位该事项。同次运行重试成功后，工作流会自动关闭它。后续版本修复时，引用原故障单和成功运行。

### 怎样用 ASCII 图解释一次交接

先确定读者要做什么判断。想知道「改哪个仓」，就标出谁维护配置、谁产生文件、谁读取它。想知道「升级后哪一步变了」，就沿同一个输入并列画出前后两条路径。想知道「失败后谁接手」，就在分支上写触发条件，末端写可观察的结果。没有交接关系的简单改动可以用一句话说明。

例如，这次 PR 能沿用已有的成本报告吗？可以从[示例仓的变更和三种拒绝结果](https://github.com/chrono-harness/chrono-harness-example/pull/41)追查 `message.txt`。

```text
基线与候选提交（message.txt 有变更）
  -> FILEMAP 读取两端登记与变更路径
     -> 影响报告选中 test:example
        +-> cost 读取影响报告 -> 成本报告 --+
        +---------------------------------> mixed 核对两份报告
                                             |-- 提交与路径都相符 -> 接受
                                             +-- 缺成本报告、绑定过期或漏掉路径 -> 拒绝
```

在图旁链接相应的版本、工作流或原始验收记录。读者就能核对 `mixed` 会在哪一步拒绝另一批变更的报告。[README 中的文件变更与判官报告](../README.zh-CN.md#文件变更与判官报告)

## 开发与发行分支

各产品沿用 [Gitflow](https://nvie.com/posts/a-successful-git-branching-model/) 的两个长期分支，在 `dev` 开发，从 `main` 发布正式版。各仓独立选版，组合版另有版本号。发行附件 `selection.json` 固定本次组合使用的组件版本。详见[产品版本政策](https://github.com/chrono-harness/chrono-harness-host-release/blob/dev/spec/catalog.json)。

### 从 Issue 到合入

1. 从最新 `dev` 创建工作树前，[判断本次交付的影响](https://github.com/chrono-harness/chrono-harness-instructions/blob/dev/docs/contributing.zh-CN.md#工作分支)。可独立交付时默认用 `feature/`。涉及稳定性、规则或门控改动，或多项改动必须一起验证时，新建 `integration/` 分支。交接时指出改变的约束或必须联合验证的结果。扩大或拆分范围后重新判断。
2. 例如，Issue #42 的修复可以用 `feature/42-report-pr-conflicts`，提交与 PR 标题写 `fix(pr): 冲突时立即结束等待`。详见[提交和 PR 的完整命名约定](https://github.com/chrono-harness/chrono-harness-instructions/blob/dev/docs/contributing.md#pr-和交付)。
3. 新增、修改或退役公开行为时，在实现 PR 中同步修改负责仓的 `spec/catalog.json`。沿用原条款 ID，登记发生变化的前置条件、可观察的验收和该产品的目标版本。同步更新[中文目录](../spec/catalog.zh-CN.json)，验收条件的标识和绑定以[正式目录](../spec/catalog.json)为准。改动受保护的原文前先查[冻结条款](../spec/graph.zh-CN.md#已冻结的三项条款)。
4. 核对候选内的全部变更范围，紧急修复也一样。运行负责仓的登记检查（本入口仓为 `mise run harness-check`），向 `dev` 提 PR，在正文关联 Issue。如果还要等 push 检查或发行才能验收，用 `Refs #42`。
5. 在 GitHub 确认合并后，核对实际落地 SHA 和 push 检查。[进度与运行证据](project-principles.zh-CN.md#进度怎样让人看明白)说明怎样找准一次运行的具体尝试。

实现进入发行后，以公开 Release 标签所指提交的登记为准。需要更新跨仓视图时，向入口仓提交对应产品的新固定引用，检查完整依赖图。参见[条款与索引](../spec/graph.zh-CN.md)及[版本选择、预览和正式交付](../spec/versions.zh-CN.md)。

### 怎样选版和晋升预览

按[语义化版本 2.0.0](https://semver.org/lang/zh-CN/)，以该产品上一个正式版的公共接口为基准。从 `1.4.2` 出发，兼容修复用 `1.4.3`，兼容新增或弃用公开功能用 `1.5.0`，不兼容变更用 `2.0.0`。多项变更一起发时取影响最大的一项。`0.x` 产品按本仓计划选版，并为接口变化说明受影响的用户、替代方案和迁移步骤。

| 来源 | 何时发布 | Git 标签 | GitHub Release |
| --- | --- | --- | --- |
| `dev` | 选定合入开发分支并通过负责仓登记检查的提交 | `vX.Y.Z-alpha.N`，N 由发布流程分配，同一目标版本的后续预览递增 | 公开预发行，勾选 **Pre-release** |
| `main` | 产品仓按登记完成预览验收，将同一固定提交晋升到正式分支 | `vX.Y.Z`，沿用已验收预览的版本核心 | 公开正式发行，清除 **Pre-release** |

晋升前先读产品仓的 `AGENTS.md`、发布登记和工作流。按登记选择派发 ref 和已公开的预览标签，核对本仓成功的检查、源码和适用的产物摘要。[下游自行决定是否升级](project-principles.zh-CN.md#谁决定下游是否升级)、何时升级、采用哪个版本、更新入口、验证平台和合入条件。采用记录留在下游。不得根据下游当前分支、采用 PR 或工作流回执选择预览。即使所有下游都留在旧版本，产品仓也能独立完成发布。

- **派发前查到同一目标版本和预览源码已有发布运行。** 接续原运行。若派发 ref 错误导致失败，按产品仓登记的 ref 重新派发。
- **预览验收失败。** 修复进入 `dev`，使用新的预发行号重新验收。已公开版本的标签和资产保留原样，正式版出错时用新版本交付修复。
- **标签触发发布。** [组件工作流](https://github.com/chrono-harness/chrono-harness-instructions/blob/v0.1.14/.github/workflows/release.yml)检出标签提交，调用 `chrono-host-release check-pushed-tag`。公开组合版前，在入口仓的发布检出中也可用[同一判官](https://github.com/chrono-harness/chrono-harness-host-release/blob/v0.1.0-alpha.24/crates/host-release/src/identity.rs)。先取回当前 `origin/dev`、`origin/main` 和本次标签，检出该标签，再运行 `mise exec -- chrono-host-release check-pushed-tag "$tag"`。测试版提交必须在开发分支历史中，正式版提交必须等于此时的 `origin/main`。拒绝时按诊断修正发布来源，再继续该仓的发布步骤。

### 核对一次组合版晋升

在本仓检出中，用 Git 和已登录的 GitHub CLI 核对[组合预览](https://github.com/chrono-harness/chrono-harness-main/releases/tag/v1.1.0-alpha.1)和[组合正式版与双平台验收](https://github.com/chrono-harness/chrono-harness-main/releases/tag/v1.1.0)。换成另一对已发布标签，也可复核相应的组合版。

```sh
preview=v1.1.0-alpha.1
stable=v1.1.0
git fetch origin refs/heads/dev:refs/remotes/origin/dev refs/heads/main:refs/remotes/origin/main tag "$preview" tag "$stable"
git rev-parse "$preview^{commit}" "$stable^{commit}"
git merge-base --is-ancestor "$preview^{commit}" origin/dev
git merge-base --is-ancestor "$stable^{commit}" origin/main
for tag in "$preview" "$stable"; do
  gh release view "$tag" --json tagName,isDraft,isPrerelease,assets \
    --jq '{tagName,isDraft,isPrerelease,selection:[.assets[]|select(.name=="selection.json")|.digest]}'
done
```

两个标签都应解析为同一提交。组合版 `v1.1.0` 两次解析均为 `27daacdae4ec41a0afcc1645979f848fc619036c`。两条祖先检查应分别退出 0。后续合入会使 `main` 前移，因此历史复核查祖先关系，上面的发布检查则核对发布时的分支顶端。

两个 Release 的 `isDraft` 均为 `false`，`isPrerelease` 依次为 `true` 和 `false`。两个 `selection` 数组应各含一份相同的清单摘要。

### 首次接入检查后怎样复核跨版本删除

晋升区间跨越首次接入时，先核对旧版是否有 `.chrono-harness/ci/check.json`。缺少登记且范围内又删除过文件时，不能把 `adoption_base` 改成旧标签来代替被删文件的登记。按首次接入提交分段核实。

1. 保留接入前各次落地检查和首次登记的原始报告。
2. 核对从首次登记到候选的检查结果。例如，`v1.2.0` 没有登记，后来迁出的 SPEC 工作流和五个 Python 文件在 [#122](https://github.com/chrono-harness/chrono-harness-main/pull/122) 有过登记。[首次接入检查](https://github.com/chrono-harness/chrono-harness-main/actions/runs/47005300066)使用当时的开发分支基线。
3. 复核后续删除时，在包含候选的分支上派发已登记的 **Harness check**。下面的命令会启动工作流，输入首次登记和候选的完整提交。

```sh
gh workflow run harness-check.yml --ref dev \
  -f base=1563c9845c08e31608889761e3d785e963211baf \
  -f candidate=91b1a2ddf15bf107e4759a9cc76919ba7bab23e9 \
  -f initial=false
```

在生成的 `check.json` 中核对 `request.base`、`request.candidate` 是否与指定提交一致，再读 `response.status`。[这次复验](https://github.com/chrono-harness/chrono-harness-main/actions/runs/48973444119)只覆盖所列区间。后续已有登记的两个端点继续按实际推送的前后提交检查。

## 更新组织路线图

跨仓工作优先复用[置顶路线图](https://github.com/chrono-harness/chrono-harness-main/issues/15)中链接的负责事项。子事项开关由 GitHub 自动展示。某项能力取得验收、原有验收失效或当前优先工作改变时，在同次交付中更新路线图，列出产品能力 ID、实际检查的范围、日期和负责仓的原始结果。维护者从[产品 SPEC 协议](../spec/graph.zh-CN.md)找到当前行为及验收条件，从产品发行记录核对交付版本。
