# 在 Chrono Harness 里怎样做决定

[English](project-principles.md) · [贡献指南](contributing.zh-CN.md) · [组件归属](../README.zh-CN.md#组件归属)

一份报告写完，谁会打开它？假如明天删掉生成它的代码，谁会失去什么？这两个问题要先于实现。一个真实的回答可能是「用户下一次打开 PR 时，需要看到哪条测试失败」。这就给了我们一个能验收的结果。仅仅知道「CI 会上传文件」，还要再问一句，谁会下载？

[外部证据](#谁负责说明一份外部数据能支持什么决定) · [首次接入](#第一次进仓库能独自工作吗) · [异常恢复](#谁接住一次失败) · [问题复现](#遇到问题下一位维护者怎样重现并修好它) · [清理](#一项工作结束桌上该留下什么) · [进度](#进度怎样让人看明白) · [依赖准入](#所有依赖怎样准入) · [下游升级](#谁决定下游是否升级) · [规则验收](#怎样知道一条规矩值得信)

## 谁负责说明一份外部数据能支持什么决定？

开发者从指令库的 `instructions/consumer-necessity` 查宿主采用的工程规则。涉及具体接口时，打开生产该事实与使用该事实的产品目录。入口仓的 [`spec/sources.json`](../spec/sources.json) 固定这些目录的提交，在入口仓运行 `mise exec -- chrono-spec show ci/collect-original-reports --format text` 阅读条款。查询其他条款时，替换对应的 `产品/能力` ID。[指令库](https://github.com/chrono-harness/chrono-harness-instructions/blob/dev/spec/catalog.json) · [SPEC 查询和归属](../spec/graph.zh-CN.md)

| 读者遇到的问题 | 负责位置与原件 |
| --- | --- |
| 第二次汇总可以沿用哪个执行结果？ | CI 的 `ci/collect-original-reports` 描述收集义务。示例仓同一运行的第二次汇总沿用了 25 份文件，新增业务执行为 0。该原件记录了提交、生产尝试和单元。[CI 验收记录](https://github.com/chrono-harness/chrono-harness-ci/issues/75#issuecomment-7240389595) |
| 下载的文件如何匹配发布者选定的版本和平台？ | distribution 的 `distribution/verified-tool-install` 定义资产选择与校验。发布清单给出期望的资产，安装者读到的文件字节提供另一个输入。[分发产品合同](https://github.com/chrono-harness/chrono-harness-distribution/blob/26885bba35c883cbe2d0cb289c2c592da3976d1d/spec/catalog.json) |

确认实际采用时，核对使用仓、版本或提交、调用位置、接口和行为证据。缺证时保留未知。对照需求审查已有实现，必要时在负责处重构，再开发并通过真实使用方的登记入口验收。更改接口时，同步迁移现役调用方、登记和测试。需求已经结束，或替代方案已覆盖原合同且现役使用方已迁移并验收，才能退役。

## 第一次进仓库，能独自工作吗？

每个仓库，包括工具仓，都从模板接入。人从 README 开始，agent 从根目录的 `AGENTS.md` 或 `CLAUDE.md` 开始。二者应能找到本仓做什么、怎样安装、改动后跑哪条检查。通用指令在上游维护，默认全部接纳。宿主可以按条关闭、只选几条，也可以追加自己的约定。上游通过模板的规则同步入口交付。[模板和选装](../README.zh-CN.md#在自己的项目中使用) · [公共指令](https://github.com/chrono-harness/chrono-harness-instructions)

工具各自建仓、构建、验证、发布。本仓是地图。打开地图应当能找到修工具的地方，安装一个工具应当只需要它公开的发行件和接口。跨仓源码路径、依赖相邻检出的构建脚本，会让搬走一个仓库就足以弄坏另一个。共享工具、依赖和证明配方各在负责处定义一次。模板默认选中工具，项目可以取消用不到的项。[组件与接口](../README.zh-CN.md#仓库如何配合)

## 谁接住一次失败？

程序离故障最近。它知道哪次读写失败、处理了多少、哪一步已经生效。它应把这些事实、原始异常及其原因链交给调用者，清理自己持有的资源。AI 有更广的上下文，可以看另一个任务是否仍在写、磁盘上什么可以回收、失败是否总落在同一行。把判断交给知道答案的一方。保留第一次失败，在已有授权和预算内处置。

| 观察到的情况 | 下一步 |
| --- | --- |
| 读固定输入时断网 | 在原期限内退避后再读，核对版本和摘要。 |
| 一批编译进程把内存用尽 | 等竞争者退出，或在登记的资源限制内降低同批并发。 |
| 磁盘已满 | 按业务目录回收已到期且无人使用的产物，确认腾出空间后再接着写。 |
| 程序拒绝非法输入 | 按合同判断该修输入还是解析器。 |

把有副作用的操作想成一次转账。没拿到回执，钱可能已经到账。先用原操作身份查账。

```text
调用方 -> 按原请求标识查服务端记录
  |-- 已经生效 -> 验收结果
  |-- 已终结且没有生效，或服务仍保证原子去重
  |     -> 故障是暂时的且预算足够？
  |        |-- 是 -> 使用原键和原输入重放
  |        +-- 否 -> 保留失败原件与恢复条件
  +-- 其余结果未知 -> 保留原句柄，等待通知，继续独立工作
```

相同原因反复出现，就在产生处修复并留下能重现它的用例。

这个差别在工作树里发生过。目录已经建好，通知用的管道却断了。旧程序退出 101，调用方连新目录的报告都没收到。修复后，调用方能读到已建目录和原始报告。另一次调度验收让两个任务同时争用输出目录，再换成两个独立目录，直接观察哪个任务应该等。[管道断开的实际结果](https://github.com/chrono-harness/chrono-harness-worktree/issues/93#issuecomment-7212452241) · [九组并发调度](https://github.com/chrono-harness/chrono-harness-judge-projects/issues/79#issuecomment-7201831317)

## 遇到问题，下一位维护者怎样重现并修好它？

在负责仓的 Issue 里写清谁受影响、从哪个入口做了什么、预期和实际结果。附上能重现问题的最小输入、版本或提交，以及程序返回的原始错误和退出码。保留一个应当继续成功的相邻用例。例如同一提交上的两个已完成运行，旧版 `run-watch` 读 `push` 返回 0，读 `workflow_run` 返回 2。用同一对运行验证修复，就能同时检查新能力和既有行为。[原始对照与公开安装件的结果](https://github.com/chrono-harness/chrono-harness-pr/issues/110)

沿失败的调用找到实际作判断的组件，在那里做最小修复。先用原输入验证，再走真实使用方平时采用的入口，记录它安装的版本和观察到的结果。首次安装使工作区变脏时，就从修复提交重新克隆，依次运行安装、查看 Git 状态、执行登记检查。这能区分本地已有状态与新用户每次都会遇到的问题。[全新检出的验收](https://github.com/chrono-harness/chrono-harness-test-git/issues/69#issuecomment-7260952471)

### 依赖更新没有产生 PR

先找产生事件的作业。核对目标分支、依赖生态、上游发布时间，再读机器人对该版本的选择结果。

- **调度缺口。** judge-ci 的 Cargo 更新来自周末发布，原来的 `daily` 只在工作日扫描。维护者把这个生态改为每天执行的原生 cron，并同步模板答案。合入后 8 秒，GitHub 就创建了新的扫描作业。
- **供应链策略。** Copier 对 mise-action v5.4.0 的扫描则明确报告了 3 天冷却期。后续应按扫描原件分别处理调度缺口、更新故障和供应链策略。具备网页权限的维护者也可以在对应生态的更新记录中使用 **Check for updates**。[judge-ci 配置与真实更新](https://github.com/chrono-harness/chrono-harness-judge-ci/pull/124) · [Copier 扫描原件](https://github.com/chrono-harness/chrono-harness-copier/actions/runs/46314924157)

### 已合并的 PR 缺少落地检查

维护者可以在 Copier 仓用 PR 编号恢复。命令从 GitHub 核实真实的自动合并、两个父提交和原 CodeQL run/attempt，再复用现有检查或调用宿主工作流。恢复发出后，打开实际作业，核对受检 SHA 和原始产物。judge-ci #88 的九项检查、Copier #108 的落地作业都通过了这条恢复路径。

验收自动触发要跟到平台实际送达的事件。judge-ci 的两次机器人合并都产生了成功的 CodeQL，但漏掉了下游运行。修复后的宿主接收普通 PR 检查的完成事件，在受保护的 dev 历史中核实实际合并及其父提交，再检出该提交执行检查。两个真实 Dependabot PR 都自动走完了这条路径。[两次自动落地检查与原始产物](https://github.com/chrono-harness/chrono-harness-judge-ci/issues/89#issuecomment-7263696960) · [维护命令与用法](https://github.com/chrono-harness/chrono-harness-copier/blob/707bdb974fb34b35e4e0c8ff571d10dec0f72d41/README.md) · [judge-ci 原件](https://github.com/chrono-harness/chrono-harness-judge-ci/issues/89#issuecomment-7263281318) · [Copier 落地作业](https://github.com/chrono-harness/chrono-harness-copier/actions/runs/46314931506)

### 并行检查互相干扰

多个仓可以并行检查。遇到并发错误，先找出共同写入的位置。

- 三个检出同时安装工具时，两个安装都在删除同一套 mise 缓存里的文件时报错。原进程退出后，依次执行这两个安装就成功了。
- 另一次，`chrono-pr pr-open` 写入本地提醒时，两个仓的检查正在核对最终快照，均报告 `untracked nonartifact input: .chrono-harness/pr-reminders.sqlite3`。维护者可以先完成检查再开 PR。已经有待跟进的 PR 时，保留原检出里的提醒，从相同提交的独立干净检出运行原检查。两个仓都用这种方式通过了检查。[失败、相同输入与恢复结果](https://github.com/chrono-harness/chrono-harness-main/issues/76#issuecomment-7261801943)

收尾时，在 Issue 或 PR 里链接原始失败、修复提交和验收结果。把下次仍会用到的判断、操作和适用条件写进负责仓已有的使用说明。多个宿主会重复遇到的取舍写在项目原则中，并链接一份实际验收。下一位维护者应能照文档找到输入、判断结果并知道从哪里恢复。

## 一项工作结束，桌上该留下什么？

Git 保存源码和项目约定。中断后可以从一次干净检出重来。任务的中间文件放在对应工作树，工作树结束时按业务目录回收。共用的安装包交给安装器的缓存。日志有滚动窗口，PR 的本地提醒也要过期。GitHub 缓存已有平台清理，直接用它。每多保留一份输出，写清谁要读、最晚何时读、谁来删。

一次编译即使写出十万个中间文件，也只管理这次编译的专属目录。生产者在专属临时根目录下分配不复用的新目录，使用者共同持有目录的使用保护。任务成功、最后一个读者退出且交接完成后，生产者整目录回收。清理时删除文件、统计占用仍需访问目录成员。不得为了清理逐个登记文件、列清单或计算摘要。业务所需的输入校验和容量保护继续生效。

不同期限的结果分开存放。例如，编译缓存可重建，供另一个任务读取的报告要单独交接，失败诊断要遵守宿主的保留窗口。中断后，维护者核对目录归属和活跃使用，保留尚待诊断的原件。保留义务结束且使用保护解除后，由维护入口回收目录。仍在使用、已被替换、归属不明或越界的路径都要保全。无需跨挂载点自动认领目录。任何路径上的链接都不能把清理范围扩大到目录外。共享缓存继续交给缓存所有者。具体边界见 [main/temporary-directories](../spec/catalog.zh-CN.json) 和[冻结规则](../spec/graph.zh-CN.md#冻结契约)。

有价值的成果在窗口内送到选定的持久存储，核实对方已收到。清理前核对实际路径、活跃使用方和未保全的独有工作。[业务目录的回收](https://github.com/chrono-harness/chrono-harness-main/issues/30)

### 一项任务跨多个仓库时

同一远端的两个独立克隆各有自己的 Git 目录。第二个克隆登记的工作树不会出现在第一个克隆的清单里。[入口需求](../spec/catalog.zh-CN.json) 要求每两小时完整检查一次登记范围，即使外部工具从未通知任务结束。生产者仍在交接后及时释放自己的合格产物。

每轮对照预期根目录核验，嵌套目录只计一次。记录失联地址、归属不明的产物和计量错误。发现检出不授予执行其中程序的权限。只有可信的所有者核实身份、读写者和保全条件后才能回收。入口宿主要求连续观察到六小时空闲才处理遗留工作，诊断原件有独立的 24 小时保留窗口。

某个所有者繁忙时，保留原因，继续处理独立目标。核对本轮原始回执并复测剩余量。分别报告识别的字节、符合处置条件的字节和实测下降量。[路线图和验收记录](https://github.com/chrono-harness/chrono-harness-main/issues/308) 说明实际覆盖范围。

## 进度怎样让人看明白？

需求在负责仓开 Issue，写出使用方与通过条件。PR、检查和交付保留 agent、会话、模型和固定提交。并行的几个 agent 可以各有署名。等待用事件。PR 冲突、换了 head，或 CI 结束，收到相应变化再行动。下次会话从 GitHub 重查，本地提醒只帮忙记住要查哪个 PR。[协作约定](contributing.zh-CN.md)

### 已知运行 ID

在负责仓核对 [仓库配置](../.chrono-harness/pr.json)，保存运行 ID、完整提交 SHA 和已知的尝试编号（attempt）。没有可用通知时，把 `run_id` 和 `head_sha` 设为原运行 ID 和 SHA，启动一次阻塞等待。

```sh
mise exec -- chrono-pr run-watch --run "$run_id" --head-sha "$head_sha"
```

命令按首次读到的 attempt 取回结果。用返回的 `repository`、`run_id`、`observed_head` 和 `run.attempt` 核对原记录，再看 `outcome` 和 `run.jobs`。同一提交重跑也会改变 attempt。若编号已变，按原编号在 GitHub 上查看原尝试。提交不符（退出 4）、证据不足（退出 2）或无法确认原尝试时，保留原记录，原检查结果仍未知。[成功和失败的实际读数](https://github.com/chrono-harness/chrono-harness-main/issues/237)

### 尚未分配运行 ID

已安装 GitHub CLI 的 `gh-webhook` 扩展、且当前账号能订阅该仓时，可以在推送候选前运行下面的命令。将仓库名换成负责仓。GitHub 通过 WebSocket 将事件交给本地标准输出。

```sh
gh webhook forward --repo chrono-harness/chrono-harness-worktree --events workflow_run,pull_request,release
```

例如，收到 `workflow_run.completed` 后，用事件中的仓库、运行 ID、attempt、SHA 和 conclusion 找到这次执行，再读取所需的作业输出与工件。PR 的合并事件给出落地提交，可据此接收 dev 的 push 检查。完成自己的接收任务后退出命令。

### 通知中断后

[gh-webhook v0.2.0](https://github.com/cli/gh-webhook/issues/43) 遇到 `1006 unexpected EOF` 可能直接退出。断线只说明通知流中断，重连也可能漏掉完成事件。确认原等待已结束后，若能定位原运行，用[已知运行 ID 的 `run-watch` 命令](#已知运行-id)核实。不要重发工作流或同时启动第二个等待。PR 是否可合并仍须核对固定 head 上的全部必需检查。

如果 GitHub 返回 `Hook already exists on this repository`，先找持有原订阅的任务接收事件。无法交接时保留待验的 PR 或运行 ID，将结果留为未知。[CLI 扩展](https://github.com/cli/gh-webhook) · [worktree 落地运行](https://github.com/chrono-harness/chrono-harness-worktree/actions/runs/46281182510)

## 所有依赖怎样准入

**冻结决策**　`main/dependency-admission` 适用于开发机、CI、模板和生成配置中的所有直接和间接依赖，包括 Git、Shell、编译器、解释器、SDK、库和验证工具。使用方指出哪一项操作用了什么功能，再声明支持该功能的最低版本。没有版本特有功能时不加版本门槛。不能按预存程序或库文件指纹、精确版本、完整输出、安装来源或等价的机器身份拒绝运行。

```text
[操作] -> [功能及最低版本] -> [实际观察] -> 满足 -> [执行并保留回执]
                                      + 缺少功能或执行失败 -> [具体诊断]
[安装者] -> [选定发行件及其清单] -> [核对下载字节]
[构建者] -> [锁文件] -> [解析构建所需依赖]
```

例如，同一版 Apple Git 的程序字节变化不影响准入。安装时收到的文件与发布清单不符仍须停止安装。已记录的执行结果只能用于当时实际运行的文件。

**解冻权限**　必须先取得决策人针对本条款和具体变更范围的单独显式授权，并在变更中指明可核对的原件。缺失、含糊或超出范围时，禁止申请解冻、替换、删除、放宽或规避。普通任务授权、维护、升级、PR 审批、检查通过和填写 `thaw` 理由都不能授权。取得授权后才适用[冻结契约](../spec/graph.zh-CN.md#冻结契约)的分步流程。[决策记录](https://github.com/chrono-harness/chrono-harness-main/issues/277)

安装检查用 `jq` 核对本条与安装检查清单都处于冻结状态。普通候选即使只加解冻理由也会失败。得到单独显式授权后，先由维护者依据授权范围处理保护规则，普通维护不得跳过检查。此检查识别登记变化，无法鉴别对话原件的真实性。

## 谁决定下游是否升级？

**冻结决策**。每个下游自行决定是否升级、何时升级、采用哪个版本，以及如何验证和合入。上游只发布自己的版本，不向下游派发采用任务、代建升级 PR 或索要验收回执。下游可以固定旧版本，也可以自行选择 Dependabot 或其他更新策略。

例如，Copier 维护者按本仓检查和预览提交发布正式版。Example 即使没有升级、没有运行模板渲染，Copier 也能完成发布。Example 何时更改模板版本由 Example 决定。任何仓库都不能用跨仓查询或手工转交回执恢复这道前置条件。

这项决定登记在 `main/downstream-upgrades`。仅在维护者明确改变决定后，才按[冻结契约](../spec/graph.zh-CN.md#冻结契约)办理变更。[决策记录](https://github.com/chrono-harness/chrono-harness-main/issues/274) · [原发布方案的历史记录](https://github.com/chrono-harness/chrono-harness-main/issues/128)

## 怎样知道一条规矩值得信？

挑一个它最容易答错的情形。比如写入已经成功，只有回信丢了。把动作、可观察的证据、允许的下一步写成模型，让机器寻找能导致第二次写入的路径。再故意放开那条限制，看它能否给出反例。实际工具还要用固定源码、原生错误和真实下游核验模型的前提。文件到期后最终可以删除，就要说清最后一个使用方何时离开、维护程序何时得到执行机会。[写入重放的可执行模型](https://github.com/chrono-harness/chrono-harness-instructions/blob/fabc9c51c9e1fa5bec811998e04db6cfc4f3a655/docs/recovery-model.md) · [工作树回收证明与验收](https://github.com/chrono-harness/chrono-harness-worktree/issues/23) · [生产判断与证明的对应关系](https://github.com/chrono-harness/chrono-harness-judge-projects/issues/23)

写给读者时，也用得上这个办法。把「异常恢复机制已生效」改成「磁盘满了，程序留下写到一半的文件名。腾出空间后，AI 核对长度，再从安全位置接着写」。读者能指出哪一步可能错，这段话才给了他判断的余地。
