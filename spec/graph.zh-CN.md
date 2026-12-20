# SPEC 目录与依赖图

[English](graph.md) · [中文目录](catalog.zh-CN.json) · [版本查询](versions.zh-CN.md) · [组件归属](../README.zh-CN.md#组件归属)

从目录查产品承诺。核对实际执行情况时，[从一条验收条件追到运行原件](#从一条验收条件追到运行原件)。修改条款前，先看[冻结契约](#冻结契约)和[已冻结的三项条款](#已冻结的三项条款)。

在本仓运行 `mise run spec-check` 验证[固定产品索引](sources.json)。检查覆盖入口提交和索引登记的宿主。绑定失效或来源缺失时，按诊断中的仓库和条件回查。目录协议、查询和离线用法由工具仓维护。[chrono-spec 目录协议](https://github.com/chrono-harness/chrono-harness-spec/blob/v0.1.8/docs/catalog.md)

工具读取[正式目录](catalog.json)。[中文目录](catalog.zh-CN.json)按相同的条款 ID 和顺序提供对照。核对验收条件身份时，以待查提交的正式目录为准。条件标识含按原文计算的内容标签，翻译可能改变标签。

## 用生产命令查询

在入口仓安装工具后，以下命令会按固定索引列出单条验收、使用方、来源及读取缺口。

```sh
mise exec -- chrono-spec graph cost.measure --reverse
mise exec -- chrono-spec graph ci/collect-original-reports --relation acceptance
mise exec -- chrono-spec graph ci/collect-original-reports --reverse --relation requires
```

入口仓和索引中 `hosts` 指定的仓库按固定提交读取登记。入口指南使用[安装请求](../.chrono-harness/installer/request.json)选定的 `chrono-instructions`。外部英文快照由[索引](sources.json)的 `provider_instructions` 指定 `chrono-provider-instructions` 读取。[mise](../.config/mise/conf.d/chrono-harness.toml) 将这个读取器单独固定在 v0.1.24，更新入口指南时保留该版本。两者都核对各自的规则、选择和指南摘要。变更快照时一起复核规则版本，工具缺失或指南不匹配时保留错误。

参数有歧义时按提示选择完整标识。先核对 `gaps`，再沿返回边的 `source` 查看负责源。反向查询只改变遍历方向。登记证明有这项关系，真实使用要看执行回执。

### 核对计划与运行结果

在变更所在仓，将 `BASE` 和 `HEAD` 设为基线与候选的完整提交 ID，先预测受影响的选测范围。运行后将 `REPORT` 设为原始检查报告的路径，核对实际操作顺序。

```sh
mise exec -- chrono-spec plan --base "$BASE" --candidate "$HEAD"
mise exec -- chrono-spec plan --report "$REPORT"
```

退出 1 时只能继续 `order` 内的操作。退出 2 表示输入有误。`matched` 只说明记录与计划一致，实际结果见 `execution_status`。显式的 `graph` 或 `plan` 片段供核对外部提供的独立关系使用。

### 在 GitHub Actions 查失败或输入

有 Actions 读取权限时，指定仓库、运行 ID 和汇总尝试号。可加 `--failure-id` 或 `--input` 及对应标识反查。

```sh
mise exec -- chrono-spec trace --repository "$REPO" --run "$RUN" --collection-attempt "$ATTEMPT"
```

查看 `catalog.entries` 的合同和使用方，再核对 trace 的操作、原生产尝试和判定。独立报告没有汇总副本，缺件时只使用已核实的部分。若判官在进程启动前拒绝，`trace.status` 可以是 `resolved`。此时从 `judgment.failure` 读取原判定，操作列表可以为空。

### 判断证据是否适用

接收方用 `assess` 按命题和用途核对原件、反证和更正，用 `decide` 在同一实测窗口内比较可能影响行动的联合情形。显式结果表的 `scope_source=caller-table` 仅供对照。需要范围授权时使用规则并核对 `scope_source=receiver-grant`。

| 结果 | 如何处理 |
| --- | --- |
| `stop` | 在已核实的范围与分辨率内停止细化。 |
| `acquire` | 查看可区分行动的事实和取证成本。 |
| `hold` | 查看缺口与重开条件。 |

用 `adoption` 复核发行物和宿主进程实际用到的程序。输入合同和外部假设见 [v0.1.8 图查询](https://github.com/chrono-harness/chrono-harness-spec/blob/v0.1.8/docs/catalog.md) 和[发行查询](https://github.com/chrono-harness/chrono-harness-spec/blob/v0.1.8/docs/versions.md)。

## 从一条验收条件追到运行原件

重跑后，维护者要判断某个单元的报告能否沿用。先在入口仓运行下面的命令，读出固定版本的验收条件、说明和证据链接。

```sh
mise exec -- chrono-spec show ci/collect-original-reports --format text
```

选定“下载的单元报告与生产者发布的原报告字节一致”这一项。记录索引所指的产品提交、能力 ID 和条件原文。不同版本可能拆分或重排条件，不能只凭序号沿用结论。目录提供线索，维护者再到对应运行核对原件。

```mermaid
flowchart TD
    I["固定索引"] -->|产品提交| S["CI 目录的单项验收条件"]
    S -.->|证据链接| R["宿主运行、候选、单元"]
    R --> J["最新作业终态"]
    R --> P["原生产尝试与发布摘要"]
    P --> U["单元包的原报告"]
    R --> G["汇总包 gather.json"]
    G -->|清单摘要| M["manifest.json"]
    M -->|唯一条目的路径和摘要| D["下载副本"]
    U --> C["维护者比对长度和摘要"]
    D --> C
    C --> B["本次字节是否一致"]
    J --> V["核实单元结果和其他必需条件"]
    P --> V
    M --> V
    D --> V
    V -->|收集判官的结果| A["汇总包根部 check.json"]
```

1. 在同一仓库、运行和候选内，分别核对[最新作业与实际生产尝试](https://github.com/chrono-harness/chrono-harness-ci/blob/b3196f98e504d693ee3e3d77c8cb1bfb55e0b256/crates/ci/src/gather.rs#L1934)。重跑可能沿用较早尝试的成功产物。用生产回执确定原件身份，不能把最新尝试号直接填入原件路径。
2. 按平台登记的摘要核对两个归档。用汇总包中 `gather.json` 记录的 `manifest_sha256` 核对清单。按单元查找唯一条目，核对路径和 SHA-256，再比较下载副本与单元包中原报告的长度和摘要。归档和归档内文件各有自己的摘要。[CI 还会核对生产回执中的摘要](https://github.com/chrono-harness/chrono-harness-ci/blob/b3196f98e504d693ee3e3d77c8cb1bfb55e0b256/crates/ci/src/gather.rs#L2171)。
3. [收集判官](https://github.com/chrono-harness/chrono-harness-judge-ci/blob/e938749b8d2c798d2ce19c1a63678a861e99dbd7/crates/judge-ci/src/collect.rs#L755) 核对固定端点、计划与结果覆盖。再单独读汇总包根部的判定。[示例运行](https://github.com/chrono-harness/chrono-harness-example/issues/814#issuecomment-7653499924) 中两份报告各 2,309,761 字节，摘要一致。两个作业均为 `success`，收集为 `gathered-unjudged`，汇总报告为 `warn`。这次观察只覆盖该单元同次收集的字节。旧内联读取、失败诊断和[跨尝试复用](https://github.com/chrono-harness/chrono-harness-ci/issues/75#issuecomment-7240389595)各需对应证据。

## 哪些关系要无环

先说明箭头在回答什么问题。上图按查阅顺序和数据流阅读。各仓各自维护事实，入口只固定产品版本。

| 问题 | 权威来源和关系 | 如何处理回路 |
| --- | --- | --- |
| 产品依赖什么 | 产品目录的 `requires` 指向直接前置。用 `needs` 查前置，用 `impact` 反查使用方。 | 同一固定索引的前置必须无环。反查不写回一条新依赖。 |
| 谁必须先完成 | 宿主登记输入、操作和交付物，执行方记录实际版本、阶段和实例。 | 将所有实际等待关系连起来，跨阶段也要检查。已发布的工具检查后续候选可以成立。若双方都要等对方产出，先拆出各自可独立使用的契约或库。 |
| 哪个结论可以沿用 | 每个结论沿完整前提回到有权说明该事实的原件，限定对象、版本、时间和用途。 | 推导必须无环。测试通过只覆盖实际执行的输入。形式证明只覆盖所证命题与假设，外部文件仍需绑定。 |
| 去哪里读说明 | 文档、规则、源码和 Issue 链接到定义或证据。 | 允许互引。引用本身不产生调度依赖，也不能证明已执行或已采用。 |

## 何时结束追查

先列出会改变行动的结果。若所有剩余情况及其组合都导向同一行动，就停止细化。否则先补最容易取得、能区分这些行动的事实。

- **一致**时记录适用范围。只问报告字节时到此为止。决定能否放行时仍要读其余必需判定。
- **冲突**时拒绝使用错绑或内容不同的文件，保留首次差异。原件后来过期不能消除已有反例。
- **缺证**时说明缺哪份原件、恢复后核对什么。当前收集缺必需输入会失败，历史复核则保留未知。独立工作继续。
- **偶发读取失败**时，只在输入固定、可安全重放且原预算尚有余量时重试。核对成功即可结束本次诊断。反复失败、累计延迟超出宿主预算或发生完整性损失时，回到负责方处理。时间耗尽不能替代必需证据。

## 冻结契约

例如，一个 agent 改变了失败时的返回值，又把对应的验收条件改成了新值。即使测试通过，调用方仍依赖原行为。维护者可以事先冻结这条 SPEC，或单独冻结记录返回值的接口文件和验收样例。

**接入条件**　各宿主分别选择冻结目标。先确认本地与 CI 使用包含 [登记判官 #354](https://github.com/chrono-harness/chrono-harness-judge-registration/pull/354) 的版本，并且实际检查会比对两端登记。入口仓原来固定的 v0.1.48 会拒绝新字段。[发行与采用进度](https://github.com/chrono-harness/chrono-harness-main/issues/232)

在 `.chrono-harness/FILEMAP.json` 根对象添加下列字段，保留已有的文件登记和冻结声明。例中只冻结 `main/behavioral-acceptance` 的行为、验收列表和前置依赖，其他条款、证据链接和实现仍可改动。整文件冻结时只填 `path`。路径相对于宿主根目录，目标须已登记。

```json
{
  "contract_freeze": [
    {"path": "spec/catalog.json", "requirement": "main/behavioral-acceptance"}
  ]
}
```

1. **冻结**。在独立候选上运行宿主登记的检查。入口仓用 `mise run harness-check`。首次加入时检查目标是否存在且唯一。声明进入目标分支后，从该基线开始保护。
2. **接手**。先读基线清单。修改实现，运行原有行为测试。若出现 `E_CONTRACT_FREEZE`，按路径和 ID 查明改动，保留契约并修正实现。删除声明、换路径或同时改测试无法解除保护。
3. **演进**。需求确实变化时，先核对该条款的授权要求。在原行加入 `"thaw": {"reason": "拆分两类失败", "impact": "调用方需分别处理两个返回值"}`，保持契约不变。等这项变更单独合入后再改契约、迁移调用方和测试，并在迁移时移除 `thaw` 重新冻结。保留 `thaw` 会继续处于解冻状态。同一 PR 里分两次提交仍按原基线检查。

冻结只约束明确登记的文件或条款。判官不会从实现推断接口语义，也不会验证解冻理由的真实性。跨仓接口由生产方冻结定义，调用方继续用行为测试核对自己实际采用的版本。[完整登记约定](https://github.com/chrono-harness/chrono-harness-judge-registration/blob/169fc7fc7ac351ec03513d0264ae16aef502dc56/README.md#冻结契约)

## 已冻结的三项条款

[宿主冻结清单](../.chrono-harness/FILEMAP.json)保护以下三项条款的行为、验收条件和前置依赖。正式目录保留这些字段的中文原文，冻结内容和条件标识保持不变。核对绑定时使用下表中的正式原件。

| 条款 | 正式原件 | 中文对照 |
| --- | --- | --- |
| 所有依赖按所需功能和最低版本准入 | [`main/dependency-admission`](catalog.json#L99-L108) · [决策 #277](https://github.com/chrono-harness/chrono-harness-main/issues/277) | [行为与三项验收](catalog.zh-CN.json#L99-L108) |
| 下游自主决定是否升级 | [`main/downstream-upgrades`](catalog.json#L111-L119) · [决策 #274](https://github.com/chrono-harness/chrono-harness-main/issues/274) | [行为与两项验收](catalog.zh-CN.json#L111-L119) |
| 按目录管理同一生命周期的临时产物 | [`main/temporary-directories`](catalog.json#L122-L131) | [行为与四项验收](catalog.zh-CN.json#L122-L131) |

`main/dependency-admission` 另有授权要求。只有决策人对本条款和变更范围的单独显式授权才允许解冻、替换、删除或放宽。未取得可核对的授权原件时保持冻结。普通任务授权、升级、审批、检查通过和填写解冻理由均不构成授权。

## 跨仓查询的设计和验收基线

[路线图 #179](https://github.com/chrono-harness/chrono-harness-main/issues/179) 的三个用例以以下行为为验收基线。`show` 只显示产品目录，`impact` 只反查产品前置。两者都不会下载并认证运行原件。

### 三个使用场景

| 谁在做决定 | 固定输入和今天的查法 | 预期输出和最小反例 |
| --- | --- | --- |
| 提交者选择检查 | 比较入口仓 `a1d24b3` 和 [`f3d3448`](https://github.com/chrono-harness/chrono-harness-main/commit/f3d3448db75676267417d37d008f1ff785750033)。人工从两端的 FILEMAP 找到变更路径，再查 projects 和[实际报告](https://github.com/chrono-harness/chrono-harness-main/actions/runs/48987984781)。 | 索引变更经 `project:spec` 选中 `test.spec`。仅改 `spec/graph.md` 不增加该义务。只读产品 impact 得到空列表不能裁定宿主无须执行。计划以宿主登记和判官为准。 |
| 维护者定位失败 | 在上述示例第 1 次尝试固定候选、单元、两个归档与清单。人工比较原件，再分别读各层结果。只用获准读取的原件，查询不得重放作业。 | 正例返回报告一致、汇总 warn。独立副本翻转一字节时返回摘要冲突和首次不符的位置；撤去原件则返回复核未知。不能把人为构造的错误记为真实运行失败。真正失败时沿请求、输入、操作、退出状态找第一处可核实的原因。 |
| agent 决定是否继续 | 先声明行动、必需证据、截止时间和可接受风险。用一个独立算例比较两个串行读取，各有 0 或 3 秒的未决延迟，剩余 5 秒。 | 四种组合中 6 秒会越界，不能只看单项就停止。改为剩余 7 秒，其他输入相同、各组合的首选行动均相同时，停止追问延迟。若还缺必需摘要，依赖它的放行仍须暂停。 |

### 数据与权责

1. **固定问题。** 使用方给出起点、方向、关系范围、版本、阶段、执行实例和所问命题。变更查询同时固定前后两端。决策查询再给出允许行动、偏好、预算和未知量的联合范围。记录范围由谁保证，不能把观察到的条目当成必需全集。
2. **读取来源。** 产品仓定义意图和条款，宿主选择规则、文件及操作，输入与执行方产生观测和回执，收集方绑定工件，判官给出适用范围内的结论。由产品提供稳定身份，跨版本拆分和合并显式映射。没有映射时保留旧命题，禁止按当前下标匹配。
3. **按关系求值。** 每条边携带两端、方向、类型、来源版本和定位。固定版本的前置、具体等待和证据推导分别判环。跨阶段等候仍须在同一等待图中检查。反查用原边反向遍历，影响查询对前后两端去重求闭包。多个必要前提一起成立才能支持一条推导，独立替代各自计算。
4. **返回可复查结果。** 机器结果给出固定输入、命中的路径、支持与反证、缺口、负责方和恢复条件。可读解释使用同一结果。只暴露已授权的定位信息。诊断可以建议恢复或停止，执行、重试、合并和发布仍由原有入口控制。

### 复验与回退

先用表中固定输入独立列出预期，再对比程序路径、结论和实际判官。逐次只改变一项输入，另测多个未知共同改变决定。更换读取顺序、增加无关文件或重复投递不得改变结论。对撤销、错绑、迟到反例和更正，将局部更新与相同输入的完整求值对照。证据过期时单列无法复验的部分。

首选按需从固定来源重建，代价是跨仓读取时间。集中存储还需维护同步、权限、失效和清理。先在相同输入和窗口报告读取量、延迟、内存及缺证比例，必要时再优化。查询出现回归时撤回对应工具或索引版本，保留原件，恢复手工核对和已有判官。不得用旧快照为变化后的对象放行。
