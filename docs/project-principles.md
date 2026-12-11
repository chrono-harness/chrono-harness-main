# 在 Chrono Harness 里怎样做决定

一份报告写完，谁会打开它？假如明天删掉生成它的代码，谁会失去什么？这两个问题要先于实现。一个真实的回答可能是「用户下一次打开 PR 时，需要看到哪条测试失败」。这就给了我们一个能验收的结果。仅仅知道「CI 会上传文件」，还要再问一句，谁会下载？

## 拿到一份外部数据，什么时候已经足够？

先写下使用方要决定什么。例如 CI 汇总要决定“指定提交和尝试所要求的单元是否成功”，安装器要决定“手里这份文件是否为选定平台的发行件”。把来源未确认的信息作为线索。确认来源后，可以记录谁陈述了什么。只有来源对该事实具有权威，或者现有前提能完整推出所需结论，并且对象、版本或时点和用途相符，使用方才能直接据此决定。同一事件中的运行结果、用户填写的标题和当前操作权限，各有自己的权威与有效范围。

事实的负责产品在既有接口合同中说明它能陈述什么。接入边界负责把来源与实际输入绑定。使用方声明所需的事实和时点，沿用已经获得且仍适用的证据。API、事件、缓存和报告都可承载同一事实。转发保留原件和观测时点。若同一事实的两份原件相冲突，先核对权威、对象与时点，再按原合同处理。冲突仍在时，依赖这一事实的决定保持未知。

| 使用方和决定 | 可以沿用的依据 | 需要另取的事实 |
| --- | --- | --- |
| CI 第二次汇总同一运行 | 已绑定提交、生产尝试、计划和结果的原单元回执。example 的第二次汇总沿用 25 份文件，新增业务执行为 0。 | 若换成另一个提交或单元，取得与新目标匹配的依据。原件缺失时按收集合同报告缺口。[原汇总验收](https://github.com/chrono-harness/chrono-harness-ci/issues/75#issuecomment-7240389595) |
| 安装选定版本和平台的资产 | 负责发行的来源给出期望摘要。已经核验且身份连续的同一字节实体可以交给安装者使用。 | 换了一份下载文件，要把它的实际字节绑定到期望摘要。重复询问同一来源的期望摘要无法建立这一绑定。[分发合同](https://github.com/chrono-harness/chrono-harness-distribution/blob/26885bba35c883cbe2d0cb289c2c592da3976d1d/spec/catalog.json) |

把一次决定采用的推导画成 DAG。根是宿主在给定范围内接受的外部事实或假设。每条推导列出共同需要的前提，同一目标可以有几组充分前提。省去一项检查时，先排除仅由它产生的原件，再从有效根推导全部使用方的目标。相互引用的报告不能自行提供依据。前提失效就重新求值，仍有完整替代推导的目标可以继续。形式化证明可以验证“前提成立时可得此结论”，入口负责提供前提对应的实际证据。

提出新验证时，写出“它要补哪项事实，哪种结果会改变决定”。例如把 SHA-256 与新收到的文件作比较，摘要不同会使安装停止。若另一个组件已对同一实体完成该项验证，可沿用原件。若要永久移除已有检查，先逐项确认原需求取消，或全部使用方已经验收覆盖原义务的替代。节省的请求、计算和维护成本按实际减少的操作计。[覆盖条款](../spec/catalog.json) · [非空退役的实际验收](https://github.com/chrono-harness/chrono-harness-judge-workflow/issues/83#issuecomment-7241234045)

## 第一次进仓库，能独自工作吗？

每个仓库，包括工具仓，都从模板接入。人从 README 开始，agent 从根目录的 AGENTS.md 或 CLAUDE.md 开始。二者应能找到本仓做什么、怎样安装、改动后跑哪条检查。通用指令在上游维护，默认全部接纳。宿主可以按条关闭、只选几条，也可以追加自己的约定。上游通过模板的规则同步入口交付。[模板和选装](../README.md#在自己的项目中使用) · [公共指令](https://github.com/chrono-harness/chrono-harness-instructions)

工具各自建仓、构建、验证、发布。本仓是地图。打开地图应当能找到修工具的地方，安装一个工具应当只需要它公开的发行件和接口。跨仓源码路径、依赖相邻检出的构建脚本，会让搬走一个仓库就足以弄坏另一个。共享工具、依赖和证明配方各在负责处定义一次。模板默认选中工具，项目可以取消用不到的项。[组件与接口](../README.md#仓库如何配合)

## 谁接住一次失败？

程序离故障最近。它知道哪次读写失败、处理了多少、哪一步已经生效。它应把这些事实、原始异常及其原因链交给调用者，清理自己持有的资源。AI 有更广的上下文，可以看另一个任务是否仍在写、磁盘上什么可以回收、失败是否总落在同一行。把判断交给知道答案的一方。

读固定输入时断了网，AI 可以在原期限内退避后再读，核对版本和摘要。一批编译进程把内存用尽，先等竞争者退出，或在登记的资源约束内减少同批并发。磁盘满时，先按业务目录回收已到期且无人使用的产物，确认腾出了空间，再接着写。程序因输入不合法而报错，修输入或解析器。一个错误号，常常对应几种不同的下一步。

把有副作用的操作想成一次转账。没拿到回执，钱可能已经到账。先用原操作身份查账。查实已经生效，就接着验收。查实旧操作已经终结且没有生效，或服务对同一标识保证去重，才有安全重放的依据。AI 自主做授权内的处置，保留第一次失败。相同原因反复出现，就在产生处修复并留下能重现它的用例。原结果查不清时写「未知」，继续独立的工作。

这个差别在工作树里发生过。目录已经建好，通知用的管道却断了。旧程序退出 101，调用方连新目录的报告都没收到。修复后，调用方能读到已建目录和原始报告。另一次调度验收让两个任务同时争用输出目录，再换成两个独立目录，直接观察哪个任务应该等。[管道断开的实际结果](https://github.com/chrono-harness/chrono-harness-worktree/issues/93#issuecomment-7212452241) · [九组并发调度](https://github.com/chrono-harness/chrono-harness-judge-projects/issues/79#issuecomment-7201831317)

## 遇到问题，下一位维护者怎样重现并修好它？

在负责仓的 Issue 里写清谁受影响、从哪个入口做了什么、预期和实际结果。附上能重现问题的最小输入、版本或提交，以及程序返回的原始错误和退出码。保留一个应当继续成功的相邻用例。例如同一提交上的两个已完成运行，旧版 `run-watch` 读 push 返回 0，读 workflow_run 返回 2。用同一对运行验证修复，就能同时检查新能力和既有行为。[原始对照与公开安装件的结果](https://github.com/chrono-harness/chrono-harness-pr/issues/110)

沿失败的调用找到实际作判断的组件，在那里做最小修复。先用原输入验证，再走真实使用方平时采用的入口，记录它安装的版本和观察到的结果。首次安装使工作区变脏时，就从修复提交重新克隆，依次运行安装、查看 Git 状态、执行登记检查。这能区分本地已有状态与新用户每次都会遇到的问题。[全新检出的验收](https://github.com/chrono-harness/chrono-harness-test-git/issues/69#issuecomment-7260952471)

依赖更新没有产生 PR 时，先找产生事件的作业。核对目标分支、依赖生态、上游发布时间，再读机器人对该版本的选择结果。judge-ci 的 Cargo 更新来自周末发布，原来的 `daily` 只在工作日扫描。维护者把这个生态改为每天执行的原生 cron，并同步模板答案。合入后 8 秒，GitHub 就创建了新的扫描作业。Copier 对 mise-action v5.4.0 的扫描则明确报告了 3 天冷却期。后续应按扫描原件分别处理调度缺口、更新故障和供应链策略。具备网页权限的维护者也可以在对应生态的更新记录中使用 **Check for updates**。[judge-ci 配置与真实更新](https://github.com/chrono-harness/chrono-harness-judge-ci/pull/124) · [Copier 扫描原件](https://github.com/chrono-harness/chrono-harness-copier/actions/runs/46314924157)

如果漏掉的是已合并 PR 的落地检查，维护者可以在 Copier 仓用 PR 编号恢复。命令从 GitHub 核实真实的自动合并、两个父提交和原 CodeQL run/attempt，再复用现有检查或调用宿主工作流。恢复发出后，打开实际作业，核对受检 SHA 和原始产物。judge-ci #88 的九项检查、Copier #108 的落地作业都通过了这条恢复路径。验收自动触发要跟到平台实际送达的事件。judge-ci 的两次机器人合并都产生了成功的 CodeQL，但漏掉了下游运行。修复后的宿主接收普通 PR 检查的完成事件，在受保护的 dev 历史中核实实际合并及其父提交，再检出该提交执行检查。两个真实 Dependabot PR 都自动走完了这条路径。[两次自动落地检查与原始产物](https://github.com/chrono-harness/chrono-harness-judge-ci/issues/89#issuecomment-7263696960) · [维护命令与用法](https://github.com/chrono-harness/chrono-harness-copier/blob/707bdb974fb34b35e4e0c8ff571d10dec0f72d41/README.md) · [judge-ci 原件](https://github.com/chrono-harness/chrono-harness-judge-ci/issues/89#issuecomment-7263281318) · [Copier 落地作业](https://github.com/chrono-harness/chrono-harness-copier/actions/runs/46314931506)

多个仓可以并行检查。遇到并发错误，先找出共同写入的位置。三个检出同时安装工具时，两个安装都在删除同一套 mise 缓存里的文件时报错。原进程退出后，依次执行这两个安装就成功了。另一次，`chrono-pr pr-open` 写入本地提醒时，两个仓的检查正在核对最终快照，均报告 `untracked nonartifact input: .chrono-harness/pr-reminders.sqlite3`。维护者可以先完成检查再开 PR。已经有待跟进的 PR 时，保留原检出里的提醒，从相同提交的独立干净检出运行原检查。两个仓都用这种方式通过了检查。[失败、相同输入与恢复结果](https://github.com/chrono-harness/chrono-harness-main/issues/76#issuecomment-7261801943)

收尾时，在 Issue 或 PR 里链接原始失败、修复提交和验收结果。把下次仍会用到的判断、操作和适用条件写进负责仓已有的使用说明；多个宿主会重复遇到的取舍写在项目原则中，并链接一份实际验收。下一位维护者应能照文档找到输入、判断结果并知道从哪里恢复。

## 一项工作结束，桌上该留下什么？

Git 保存源码和项目约定。中断后可以从一次干净检出重来。任务的中间文件放在对应工作树，工作树结束时按业务目录回收。共用的安装包交给安装器的缓存。日志有滚动窗口，PR 的本地提醒也要过期。GitHub 缓存已有平台清理，直接用它。每多保留一份输出，写清谁要读、最晚何时读、谁来删。

有价值的成果在窗口内送到选定的持久存储，核实对方已收到。清理前核对实际路径、活跃使用方和未保全的独有工作。借用工具还握在别人手中，到点应提醒归还；钟响本身不能把工具从别人手里拿走。[业务目录的回收](https://github.com/chrono-harness/chrono-harness-main/issues/30)

## 进度怎样让人看明白？

需求在负责仓开 Issue，写出使用方与通过条件。PR、检查和交付保留 agent、会话、模型和固定提交。并行的几个 agent 可以各有署名。等待用事件；PR 冲突、换了 head，或 CI 结束，收到相应变化再行动。下次会话从 GitHub 重查，本地提醒只帮忙记住要查哪个 PR。[协作约定](contributing.md)

已安装 GitHub CLI 的 `gh-webhook` 扩展、且当前账号能订阅该仓时，可以在推送候选前运行下面的命令。将仓库名换成负责仓。GitHub 通过 WebSocket 将事件交给本地标准输出。

```sh
gh webhook forward --repo chrono-harness/chrono-harness-worktree --events workflow_run,pull_request,release
```

例如，收到 `workflow_run.completed` 后，用事件中的仓库、运行 ID、attempt、SHA 和 conclusion 找到这次执行，再读取所需的作业输出与工件。PR 的合并事件给出落地提交，可据此接收 dev 的 push 检查。如果 GitHub 返回 `Hook already exists on this repository`，先找持有原订阅的任务接收事件。无法交接时保留待验的 PR 或运行 ID，将结果留为未知。完成自己的接收任务后退出命令。[CLI 扩展](https://github.com/cli/gh-webhook) · [worktree 落地运行](https://github.com/chrono-harness/chrono-harness-worktree/actions/runs/46281182510)

开发先进 dev。正式版从已验证的候选晋升 main。用户可在任何分支选正式版、测试版或确切版本，每次安装按所选通道解析。项目依赖与 Actions 交给 Dependabot，必需检查通过后自动合入 dev。路线图上把「已合入」「已发布」「使用方已经用过」写清楚，读者才能判断自己现在可以做什么。[版本与更新](../README.md#在自己的项目中使用) · [实时路线图](https://github.com/chrono-harness/chrono-harness-main/issues/15)

## 怎样知道一条规矩值得信？

挑一个它最容易答错的情形。比如写入已经成功，只有回信丢了。把动作、可观察的证据、允许的下一步写成模型，让机器寻找能导致第二次写入的路径。再故意放开那条限制，看它能否给出反例。实际工具还要用固定源码、原生错误和真实下游核验模型的前提。文件到期后最终可以删除，就要说清最后一个使用方何时离开、维护程序何时得到执行机会。[写入重放的可执行模型](https://github.com/chrono-harness/chrono-harness-instructions/blob/fabc9c51c9e1fa5bec811998e04db6cfc4f3a655/docs/recovery-model.md) · [工作树回收证明与验收](https://github.com/chrono-harness/chrono-harness-worktree/issues/23) · [生产判断与证明的对应关系](https://github.com/chrono-harness/chrono-harness-judge-projects/issues/23)

写给读者时，也用得上这个办法。把「异常恢复机制已生效」改成「磁盘满了，程序留下写到一半的文件名；腾出空间后，AI 核对长度，再从安全位置接着写」。读者能指出哪一步可能错，这段话才给了他判断的余地。
