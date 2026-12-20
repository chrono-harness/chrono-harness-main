# How Chrono Harness makes decisions

[中文](project-principles.zh-CN.md) · [Contributing](contributing.md) · [Component ownership](../README.md#component-ownership)

<a name="在-chrono-harness-里怎样做决定"></a>

Who will open a report? What would they lose if we stopped producing it tomorrow? “When I open my pull request, I need to see which test failed” gives us a result we can verify. “CI uploads the file” leaves a question open. Who downloads it?

[Evidence](#what-can-external-data-prove) · [First checkout](#can-a-new-contributor-work-independently) · [Recovery](#who-handles-a-failure) · [Reproduction](#how-can-the-next-maintainer-reproduce-and-fix-the-problem) · [Cleanup](#what-should-remain-after-a-task) · [Run evidence](#how-do-we-track-progress) · [Dependencies](#which-dependencies-can-run) · [Upgrades](#who-decides-when-to-upgrade) · [Testing a rule](#how-can-we-tell-whether-a-rule-works)

<a name="谁负责说明一份外部数据能支持什么决定"></a>

## What can external data prove?

Start with the decision the reader needs to make. Look up `instructions/consumer-necessity` in the [Instructions catalog](https://github.com/chrono-harness/chrono-harness-instructions/blob/dev/spec/catalog.json) for the engineering rule the host adopts. For a specific interface, check the catalogs of both the producer and the consumer. The [index](../spec/sources.json) pins their commits. From this repository, run `mise exec -- chrono-spec show ci/collect-original-reports --format text`, substituting the relevant `product/capability` ID. See [SPEC queries and ownership](../spec/graph.md).

| Decision | Source and limits of the evidence |
| --- | --- |
| Which results can a second collection reuse? | `ci/collect-original-reports` defines CI's duties. In the [Example run](https://github.com/chrono-harness/chrono-harness-ci/issues/75#issuecomment-7240389595), a second collection reused 25 files from the same run and executed zero additional product operations. The originals identify the commit, producing attempt and unit. |
| Did the installer get the publisher's chosen version for this platform? | [`distribution/verified-tool-install`](https://github.com/chrono-harness/chrono-harness-distribution/blob/26885bba35c883cbe2d0cb289c2c592da3976d1d/spec/catalog.json) defines asset selection and verification. The release manifest identifies the expected asset. The installer supplies the other input by reading the bytes it received. |

To establish actual adoption, identify the consuming repository, revision, call site, interface and observed behavior. Leave missing facts unknown. Audit the existing implementation against the requirement, refactor at the owner where needed, then develop and verify through the consumer's registered entry point. When an interface changes, migrate active callers, registrations and tests together. Retire a capability only when its requirement has ended or a verified replacement covers the contract and active users have migrated.

<a name="第一次进仓库能独自工作吗"></a>

## Can a new contributor work independently?

Every repository, including each tool repository, starts from the template. A person opens the [README](../README.md). An agent reads `AGENTS.md` or `CLAUDE.md` at the root. Either route should explain the repository's purpose, how to install it and which check to run after a change.

The template's rule sync delivers [shared instructions](https://github.com/chrono-harness/chrono-harness-instructions) from upstream. Hosts accept all rules by default. They can exclude individual rules, select a subset and add local conventions. The template selects tools by default. Hosts can deselect the ones they do not use.

This repository maps [components to owners](../README.md#component-ownership). Each tool has its own repository, build, checks and releases. Its public artifacts and interfaces should suffice for installation. A build that reads source from a neighboring checkout can break when that checkout moves. Define shared tools, dependencies and proof procedures once at their owners.

<a name="谁接住一次失败"></a>

## Who handles a failure?

The program knows which read or write failed, how far it got and what already took effect. It releases its resources and gives the caller those facts, the original exception and its chain of causes. An AI agent can also see whether another task is still writing, which files can be reclaimed and whether the same line keeps failing. Preserve the first failure and act within the existing authorization and budget.

| Observation | Next step |
| --- | --- |
| A connection drops while reading fixed input. | Back off within the original deadline, retry that read and verify the version and digest. |
| A batch of compilers exhausts memory. | Wait for competing tasks to finish or reduce concurrency within the registered resource limits. |
| The disk fills up. | Reclaim expired, unused outputs in their task directories. Check that space is available before resuming the write. |
| A program rejects invalid input. | Correct the input or fix the parser, depending on the contract. |

A missing receipt for a write is like a missing receipt for a bank transfer. The money may already have arrived. Look up the original operation before trying again.

```text
Caller -> service records for the original request ID
  |-- effect confirmed -> verify the result
  |-- finished without effect, or service still guarantees atomic deduplication
  |     -> transient failure and budget left? -> yes -> replay the same key and input
  |                                          -> no  -> keep the failure and recovery conditions
  +-- otherwise unknown -> keep the original handle, wait and continue independent work
```

If the cause recurs, fix it at the source and keep a reproducer. A worktree directory once existed even though its notification pipe had broken. The old program exited 101 before the caller received its report. [After the fix](https://github.com/chrono-harness/chrono-harness-worktree/issues/93#issuecomment-7212452241), the caller could identify the created directory and read the original report. In [nine scheduling cases](https://github.com/chrono-harness/chrono-harness-judge-projects/issues/79#issuecomment-7201831317), running two tasks first with a shared output directory and then with separate directories showed when a task had to wait.

<a name="遇到问题下一位维护者怎样重现并修好它"></a>

## How can the next maintainer reproduce and fix the problem?

In the owner's issue, identify the affected user, entry point, steps, expected and actual results. Attach the smallest reproducing input, version or commit, original error and exit code. Keep a nearby case that should still work. For two completed runs on one commit, the old `run-watch` returned 0 for `push` and 2 for `workflow_run`. [Rechecking the pair with the public release](https://github.com/chrono-harness/chrono-harness-pr/issues/110) tested both the fix and the existing behavior.

Follow the failed call to the component that made the decision. Make the smallest fix there, verify the original input, then try the consumer's usual entry point. Record the installed version and observed outcome. When first installation leaves a dirty checkout, [clone the fixed commit afresh](https://github.com/chrono-harness/chrono-harness-test-git/issues/69#issuecomment-7260952471), install, inspect Git status and run the registered check. That separates pre-existing local state from a problem every new user will see.

### No dependency update PR appeared

Find the job responsible for the event. Check the target branch, ecosystem and upstream release time, then read the bot's decision for that version.

- **Schedule gap.** A judge-ci Cargo update shipped on a weekend. The old `daily` schedule scanned only on weekdays. Maintainers switched that ecosystem to a native cron schedule covering every day and updated the template answers. GitHub created a scan job eight seconds after merge. See the [configuration and actual update](https://github.com/chrono-harness/chrono-harness-judge-ci/pull/124).
- **Supply chain policy.** [Copier's scan](https://github.com/chrono-harness/chrono-harness-copier/actions/runs/46314924157) explicitly reported a three-day cooldown for mise-action v5.4.0. Use the scan record to distinguish policy delays and scheduling gaps from update failures. Maintainers with web access can use **Check for updates** in that ecosystem's update history.

### A merged PR has no push check

In the Copier repository, use the [maintenance command](https://github.com/chrono-harness/chrono-harness-copier/blob/707bdb974fb34b35e4e0c8ff571d10dec0f72d41/README.md) with the PR number. It verifies the actual automatic merge, both parents and the original CodeQL run and attempt on GitHub. It reuses an existing check or invokes the host workflow. Inspect the actual job, checked SHA and original artifacts. This recovered [nine checks for judge-ci #88](https://github.com/chrono-harness/chrono-harness-judge-ci/issues/89#issuecomment-7263281318) and [Copier #108's push job](https://github.com/chrono-harness/chrono-harness-copier/actions/runs/46314931506).

To verify automatic triggering, follow events GitHub actually delivered. Two bot merges in judge-ci had successful CodeQL runs but no follow-up runs. The fixed host receives completion events for ordinary PR checks, verifies the merge and parents in protected `dev` history, then checks out and checks that commit. [Two real Dependabot PRs](https://github.com/chrono-harness/chrono-harness-judge-ci/issues/89#issuecomment-7263696960) completed the automatic path.

### Parallel checks interfere

Look for a shared write location before reducing concurrency across repositories. [Two incidents](https://github.com/chrono-harness/chrono-harness-main/issues/76#issuecomment-7261801943) illustrate different remedies.

- Three checkouts installed tools together. Two installers failed deleting files in the same mise cache. Once the original processes exited, running those two installations in sequence succeeded.
- While `chrono-pr pr-open` wrote local reminders, two repositories checking their final snapshots reported `untracked nonartifact input: .chrono-harness/pr-reminders.sqlite3`. Finish the check before opening a PR when possible. For a PR that still needs follow-up, keep the reminders in the original checkout and run the original check in a separate clean checkout of the same commit. Both repositories passed this way.

At handoff, link the original failure, fix commit and acceptance result from the issue or PR. Put reusable steps, decisions and their conditions in the owner's existing guide. If the trade-off recurs across hosts, explain it in these principles with a link to an actual verification.

<a name="一项工作结束桌上该留下什么"></a>

## What should remain after a task?

Keep source and project conventions in Git so a clean checkout can restart the work. Keep intermediate files in the task's worktree. Let the installer manage shared packages and GitHub expire its caches. Rotate logs and expire local PR reminders. For each additional output, specify who needs it, by when and who removes it.

A build can produce 100,000 intermediate files. The producer gives it a fresh, dedicated directory under its temporary root. Consumers hold usage leases on that directory. Once the task succeeds, the last reader exits and handoff is complete, the producer reclaims the whole directory. Deleting files and measuring space can require traversal. Never register files individually, generate a file list or compute digests for cleanup. Required input checks and capacity limits still apply.

Separate outputs with different lifetimes. A build cache can be rebuilt, a report for another task needs its own handoff, and diagnostics follow the host's limited retention window. Transfer valuable results to the chosen durable store within that window and confirm receipt.

After interruption, check the real path, ownership, active users and any unique work still at risk. Preserve original failures needed for diagnosis. The maintenance entry point can reclaim the directory once obligations and usage protections end. Preserve active, replaced, unowned or out-of-bounds paths. Never follow a link to delete external content. Cleanup need not claim directories across mount points. Shared caches stay with their owners. See the [English criteria for `main/temporary-directories`](../spec/graph.md#temporary-directories), the [original catalog](../spec/catalog.json), the [freeze procedure](../spec/graph.md#contract-freeze) and [directory cleanup evidence](https://github.com/chrono-harness/chrono-harness-main/issues/30).

### When a task uses several repositories

Two clones of the same remote have separate Git directories. A worktree registered with the second clone is absent from the first clone's list. [The entry requirement](../spec/catalog.json) calls for a full pass over declared storage every two hours, even if an external client never signals completion. Producers still release their own eligible outputs at handoff.

Compare each round with the expected roots. Count a nested directory once. Record missing attachments, unowned output and measurement errors. Discovery alone grants no permission to run the programs in a checkout. Only a trusted owner can reclaim its resources after checking identity, readers, writes and preservation. The entry host requires six observed idle hours for abandoned work. A diagnostic original has a separate 24-hour window.

If one owner is busy, keep its reason and continue with independent targets. Match the original receipts to this round and measure what remains. Report identified bytes, eligible bytes and the measured reduction separately. See [the rollout and its acceptance evidence](https://github.com/chrono-harness/chrono-harness-main/issues/308) for actual host coverage.

<a name="进度怎样让人看明白"></a>

## How do we track progress?

Name the consumer and acceptance criteria in the owner's [issue](contributing.md). Record the agent, session, model and exact commit for PRs, checks and deliveries. Each agent can identify its own work. Act on events such as PR conflicts, a new head or CI completion. In the next session, recheck GitHub. Local reminders only identify which PR to inspect.

### A run ID is available

Check the owner's [repository configuration](../.chrono-harness/pr.json). Save the run ID, full commit SHA and attempt number if known. Without a notification channel, start one blocking wait for that run. Set `run_id` and `head_sha` to the original values.

```sh
mise exec -- chrono-pr run-watch --run "$run_id" --head-sha "$head_sha"
```

The command follows the attempt it first reads. Match `repository`, `run_id`, `observed_head` and `run.attempt` to the original record before reading `outcome` and `run.jobs`. A rerun on the same commit changes the attempt. If it changed, locate the original attempt by number on GitHub. A mismatched SHA (exit 4), insufficient evidence (exit 2) or an unconfirmed attempt leaves the original result unknown. Keep the record. See [observed success and failure results](https://github.com/chrono-harness/chrono-harness-main/issues/237).

### GitHub has not assigned a run ID yet

If you have the [`gh-webhook` extension](https://github.com/cli/gh-webhook) for GitHub CLI and permission to subscribe, start forwarding before pushing the candidate. Substitute the owning repository. GitHub sends events over a WebSocket to local standard output.

```sh
gh webhook forward --repo chrono-harness/chrono-harness-worktree --events workflow_run,pull_request,release
```

On `workflow_run.completed`, use the repository, run ID, attempt, SHA and conclusion to locate that execution. Read the required job output and artifacts. A PR merge event identifies the commit for the `dev` push check. See a [worktree push run](https://github.com/chrono-harness/chrono-harness-worktree/actions/runs/46281182510). Stop your forwarding command when you finish receiving events.

### Notifications stop

[`gh-webhook` v0.2.0](https://github.com/cli/gh-webhook/issues/43) can exit on `1006 unexpected EOF`. This tells you the stream broke. Reconnecting can miss a completion event. Once the first wait has ended, use [`run-watch` with the original run ID](#a-run-id-is-available) if you can identify the run. Do not redispatch the workflow or start a second simultaneous wait. Before merging, verify every required check against the fixed PR head.

If GitHub returns `Hook already exists on this repository`, ask the task holding the subscription to receive the event. If handoff fails, keep the pending PR or run ID and mark its result unknown.

<a name="所有依赖怎样准入"></a>

## Which dependencies can run?

**Frozen decision.** [`main/dependency-admission`](../spec/graph.md#dependency-admission) covers every direct and transitive dependency on developer machines, in CI, in templates and in generated configuration. This includes Git, shells, compilers, interpreters, SDKs, libraries and verification tools. Identify the feature an operation uses and declare the minimum version that supports it. Omit the version floor if no version-specific feature is needed.

Never reject a suitable dependency by matching a stored executable or library fingerprint, exact version, complete output, installation source or equivalent machine identity.

```text
Operation -> feature and minimum version -> observed capability
             |-- present -> execute -> keep the result or diagnose the actual failure
             +-- absent  -> identify the missing feature
Installer -> selected release and manifest -> check downloaded bytes
Builder   -> lockfile -> resolve build dependencies
```

For example, changing the executable bytes of the same Apple Git version does not disqualify it. A download that disagrees with the release manifest still stops installation. A recorded execution result applies only to the file that actually ran.

**Authority to thaw.** First obtain separate, explicit authorization from the decision maker for this clause and the exact scope of the change. Cite the verifiable original in the change. If authorization is missing, ambiguous or out of scope, do not request a thaw, replace, remove, relax or bypass the clause. Ordinary task authorization, maintenance, upgrades, PR approval, passing checks and a `thaw` reason grant no such authority. Only after authorization may you follow the staged [freeze procedure](../spec/graph.md#contract-freeze). See the [decision record](https://github.com/chrono-harness/chrono-harness-main/issues/277).

The installation check uses `jq` to confirm that both this clause and the installation checklist remain frozen. Even adding a thaw reason alone fails on an ordinary candidate. After separate explicit authorization, maintainers must first address the protection rule within that scope. Routine maintenance must never skip the check. It detects registration changes and cannot authenticate an original conversation.

<a name="谁决定下游是否升级"></a>

## Who decides when to upgrade?

**Frozen decision.** Each downstream chooses whether and when to upgrade, which version to adopt and how to verify and merge it. Upstreams release their own versions. They must not dispatch adoption tasks, open upgrade PRs for consumers or ask for acceptance receipts. A downstream can pin an older version, choose Dependabot or use another update strategy.

Copier can publish a stable release using its own checks and accepted preview commit even if Example has neither upgraded nor rendered the template. Example decides when to change its template version. No repository may reinstate a downstream prerequisite through a cross-repository query or a manually forwarded receipt.

The catalog records this decision as [`main/downstream-upgrades`](../spec/graph.md#downstream-upgrades). Only after maintainers explicitly change the decision may they use the [freeze procedure](../spec/graph.md#contract-freeze). See the [decision](https://github.com/chrono-harness/chrono-harness-main/issues/274) and [earlier release plan](https://github.com/chrono-harness/chrono-harness-main/issues/128).

<a name="怎样知道一条规矩值得信"></a>

## How can we tell whether a rule works?

Choose a case likely to break the rule. Suppose a write succeeds and only the reply is lost. Model the actions, observable evidence and allowed next steps. Have the machine search for a path that writes twice. Deliberately relax the restriction and see whether the model finds a counterexample.

Check the model's assumptions against pinned production source, native errors and real consumers. To claim that an expired file will eventually be deleted, specify when its last reader leaves and when maintenance gets a chance to run. See the [write replay model](https://github.com/chrono-harness/chrono-harness-instructions/blob/fabc9c51c9e1fa5bec811998e04db6cfc4f3a655/docs/recovery-model.md), [worktree cleanup proof and verification](https://github.com/chrono-harness/chrono-harness-worktree/issues/23) and [mapping from production decisions to proofs](https://github.com/chrono-harness/chrono-harness-judge-projects/issues/23).

Make the same test possible for readers. “Recovery works” gives them little to inspect. “When the disk filled, the program recorded the partial file's name. After freeing space, the agent checked its length and resumed at a safe offset.” A reader can now identify the step that might fail.
