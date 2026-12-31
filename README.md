# Chrono Harness

[简体中文](README.zh-CN.md) · [Project roadmap](https://github.com/chrono-harness/chrono-harness-main/issues/15) · [Contributor guide](docs/contributing.md)

Chrono Harness helps multiple agents develop software together. A contributor can pick up an Issue, see who owns each change, follow the checks to their original results and continue from the last verified step.

| I want to… | Start here |
| --- | --- |
| Set up a repository | [New project](#new-project) or [existing project](#existing-project) |
| Change a component | [Owners](#component-ownership), [local commands](.chrono-harness/USAGE.md) and [release flow](#from-issue-to-release) |
| Understand a requirement | [SPEC queries](spec/graph.md), [version history](spec/versions.md) and [project principles](docs/project-principles.md) |
| Diagnose a failed check | [PR results](#trace-a-pull-request-check) and [change reports](#read-the-impact-and-cost-reports) |
| Find retained work | [Storage and recovery](#storage-and-recovery) |

<a id="在自己的项目中使用"></a>

## Install in your project

### New project

Open the [GitHub template](https://github.com/chrono-harness/chrono-harness-template/generate), select **Use this template → Create a new repository**, then clone your repository. Install mise and run these commands at the root.

```sh
mise trust
mise run harness-setup
```

The template's `main` branch uses stable releases for its default components. Run `mise current` to see installed versions and start with `AGENTS.md` or `CLAUDE.md`. See the [latest stable template](https://github.com/chrono-harness/chrono-harness-template/releases/latest), [first install and reinstall of 20 products on macOS arm64 and Linux x86_64](https://github.com/chrono-harness/chrono-harness-template/issues/97#issuecomment-7177407911) and [in-place upgrade on macOS](https://github.com/chrono-harness/chrono-harness-template/issues/97#issuecomment-7178130764).

### Existing project

Install Git, uv and mise. From the project root, run

```sh
uvx --from copier==9.19.1 copier copy --prereleases gh:chrono-harness/chrono-harness-copier .
mise trust
mise run harness-setup
```

Copier asks for your GitHub repository and records the template version. The default selection includes released tools, Rust and Verus. Press Space to clear any options, including all of them. See [Copier's update instructions](https://github.com/chrono-harness/chrono-harness-copier).

### Generate a skill

Run `mise current` to check which tools your template selected. Follow [default adoption](https://github.com/chrono-harness/chrono-harness-main/issues/402) for the Copier and template versions. You can also install [chrono-skills v0.1.1](https://github.com/chrono-harness/chrono-harness-skills/releases/tag/v0.1.1) on Linux x86_64 or macOS arm64. Check the release digest and put the executable on PATH alongside Verus and its Rust toolchain.

Copy the [review example](https://github.com/chrono-harness/chrono-harness-skills/tree/ef644524ac8444d3064f562fc8b78801459bf63a/examples/review) to `review/`. Review the trusted Rust source before running it.

```sh
chrono-skills generate review
chrono-skills check review
```

The [catalog](https://github.com/chrono-harness/chrono-harness-skills/blob/ef644524ac8444d3064f562fc8b78801459bf63a/spec/catalog.json) links the prerequisites in order from `judge-registration/rust-function-contracts` to `skills/decide`, `skills/project` and `skills/check`. [Verus checks the policy](https://github.com/chrono-harness/chrono-harness-skills/blob/ef644524ac8444d3064f562fc8b78801459bf63a/README.md#evidence-and-limits). The host supplies the facts and permissions. A byte match cannot establish consent or predict how an agent will act.

### Select versions and register files

Copier's defaults use the versions in the recipe. On any branch or detached commit, `CHRONO_TOOL_CHANNEL=preview mise run harness-setup` overrides saved choices once. You can also specify `stable` or a full release tag. Each selected tool needs a public release. The next ordinary setup restores saved choices.

From Copier v0.1.34, set `tool_install_channels=preview` and `tool_versions` to `{"chrono-pr":"stable","chrono-diagnostics":"v0.1.0"}` to track stable PR releases, pin diagnostics and preview everything else. Update older templates first. [Template selection guide](https://github.com/chrono-harness/chrono-harness-template/blob/dev/.chrono-harness/USAGE.md#保存各工具的版本选择)

The [host configuration](https://github.com/chrono-harness/chrono-harness-template/blob/main/.chrono-harness/config.json) selects [FILEMAP.json](https://github.com/chrono-harness/chrono-harness-template/blob/main/.chrono-harness/FILEMAP.json) through `registries.filemap`. To register project files, put `filemap.project.json` next to the root file. Each sibling matching `filemap.*.json` contributes its `files` array after the root rows, in filename order. Read the result with `chrono-judge-registration filemap .chrono-harness/FILEMAP.json`. Some hosts also describe responsibilities in `FILEMAP.md`. Consult registration and the actual PR or push results for the active checks. [Reader and examples](https://github.com/chrono-harness/chrono-harness-judge-registration/releases/tag/v0.1.22)

<a id="复现已经过双平台检查的一组正式版"></a>

### Reproduce a verified installation

To match a teammate's environment on macOS arm64 or Linux x86_64, start in a fresh directory. This snapshot selects 21 commands from 20 products, including `chrono-ci v0.1.31`, `chrono-judge-routes v0.1.15`, `chrono-pr v0.1.33` and `chrono-worktree v0.1.29`.

```sh
git clone https://github.com/chrono-harness/chrono-harness-template.git
cd chrono-harness-template
git checkout --detach 1b91934f02ae6774b0b34ec1af14a21b0ed9d409
mise trust
mise run harness-setup
mise current
sh .chrono-harness/check-template-host.sh chrono-harness/chrono-harness-template main "$(mise which chrono-pr)"
```

For an existing project, copy the relevant tags from [the pinned answers](https://github.com/chrono-harness/chrono-harness-template/blob/1b91934f02ae6774b0b34ec1af14a21b0ed9d409/.chrono-harness/template-answers.yml) into `tool_versions`. Compare the platform checksums and host results with the [installation evidence](https://github.com/chrono-harness/chrono-harness-template/issues/231) or the [historical v1.2.0 bundle](https://github.com/chrono-harness/chrono-harness-main/releases/tag/v1.2.0).

<a id="项目依赖与-github-actions-的自动更新"></a>

### Manage dependency updates

Dependabot's `daily` schedule runs on weekdays. The judge-ci Cargo and Copier Actions jobs use daily cron schedules including weekends. New template repositories check Actions by default. For other projects select package managers, directories and schedules in `dependabot_updates`. Enable **Allow auto-merge** and required PR checks in GitHub for automatic merges into `dev` after checks pass. Use `dependabot_auto_merge: false` to keep manual merges. [Template configuration](https://github.com/chrono-harness/chrono-harness-template/blob/dev/.chrono-harness/USAGE.md#依赖更新) · [Repository runs](https://github.com/chrono-harness/chrono-harness-main/issues/50) · [Schedule semantics](https://docs.github.com/en/code-security/reference/supply-chain-security/dependabot-options-reference#interval)

GitHub copies workflows and Dependabot configuration when you create a repository. Each product release updates its installation Action with SHA-256 digests for Linux x86_64 and macOS arm64. Consumers pin complete Action commits so reruns install the same files. Each receives its own update PRs after its scan interval and cooldown. See the [template](https://github.com/chrono-harness/chrono-harness-template/pull/126) and [example](https://github.com/chrono-harness/chrono-harness-example/pull/683) updates for `chrono-pr`.

Existing consumers can update with Copier or pin installation Actions in their own CI. [Copier v0.1.61](https://github.com/chrono-harness/chrono-harness-copier/releases/tag/v0.1.61) introduced `check_component_actions` to select the tools needed by a check. The workflow pins the installation Actions and registers separate Dependabot groups. Local setup uses mise selections. Where GitHub workflow lockfiles are enabled, lock indirect dependencies of composite Actions too. [Entry configuration](https://github.com/chrono-harness/chrono-harness-main/pull/109) · [Inputs verification](https://github.com/chrono-harness/chrono-harness-inputs/actions/runs/46637399648) · [GitHub lockfiles](https://docs.github.com/en/actions/how-tos/secure-your-work/lock-workflow-dependencies) · [Adoption record](https://github.com/chrono-harness/chrono-harness-main/issues/102)

<a id="开发组件"></a>

## Develop a component

This repository is the project entry point. Unless a request specifies a narrower scope, consider the entire project. Use the [ownership table](#component-ownership) to find the right repository. Start from its latest `dev`, read its root guide and submit the change to that repository. Each product releases independently from its own repository. See [the example project](https://github.com/chrono-harness/chrono-harness-example) for a business workflow.

Maintain observable behavior, acceptance criteria and dependencies in the product's `spec/catalog.json`. Here, run `mise exec -- chrono-spec list pr` to list capabilities and `mise exec -- chrono-spec show pr/run-watch` to inspect one. Before changing a shared implementation, check the baseline's [frozen contracts](spec/graph.md#contract-freeze). Agents can protect agreed behavior, acceptance criteria and interface files while implementation work continues. For a guide to deciding which work to keep, start with [who will open the report](docs/project-principles.md).

<a id="从-issue-到正式版"></a>

## From Issue to release

Open the Issue in the responsible product repository. Give each acceptance result a checkbox. Agents state their scope in the discussion and link PRs and checks for the next contributor. Use **Issues → Milestones** for the target version. Link independently deliverable child issues to an entry roadmap for cross-repository work. GitHub tracks progress from their actual states. [Copier roadmap](https://github.com/chrono-harness/chrono-harness-copier/issues/6) · [PR tool release pilot](https://github.com/chrono-harness/chrono-harness-pr/issues/5)

Use SemVer and Conventional Commits for commits and PR titles. See [development and release branches](docs/contributing.md#development-and-release-branches).

```text
Product Issue with users, results and target version
  -> branch from dev -> required PR checks -> merge into dev
  -> check the push for the landed SHA -> publish vX.Y.Z-alpha.N
  -> publisher verifies local checks, public tag, commit and asset digests
       +-- failure -> attach input and result to Issue -> fix on dev -> new preview
       +-- success -> promote same commit to main -> publish vX.Y.Z
                       -> close milestone when all work is complete
```

**Consumers control upgrades.** Each downstream project can keep its version or choose its own upgrade timing, version and update process. Publishers use their own checks and public preview. They do not dispatch work downstream, open adoption PRs on behalf of consumers or require reports from them. [Frozen decision](https://github.com/chrono-harness/chrono-harness-main/issues/274) · [Who decides when to upgrade](docs/project-principles.md#who-decides-when-to-upgrade)

For example, [v1.1.0-alpha.1](https://github.com/chrono-harness/chrono-harness-main/releases/tag/v1.1.0-alpha.1) and [v1.1.0](https://github.com/chrono-harness/chrono-harness-main/releases/tag/v1.1.0) both point to `27daacd`. [Verify the promotion](docs/contributing.md#verify-a-bundle-promotion) by comparing release flags, the two-platform installation record and SHA-256 digests for both copies of `selection.json`.

<a id="在-github-上识别参与工作的-agent"></a>

### Identify agents in GitHub

Use the event's `session` to locate the original session. Codex records `CODEX_THREAD_ID`, which works with `codex resume <session>`. Generate one UUIDv4 only if the runtime gives no ID. Child sessions name their immediate `parent`. Sessions working on the same `task` have distinct events.

At session start, [locate the installed command](CLAUDE.md#collaborationgithub-agent-identity) before running `chrono-instructions machine`. If PATH selects a mise shim, use `MISE_OFFLINE=1 mise --no-config where http:chrono-instructions` to find the installation and call its executable by absolute path. Keep the checkout's trust unchanged. Show the public machine name once in the first reply. On failure, report the error and keep the name unknown.

The tool reads a one-line alias such as `build-a` from `~/.chrono-harness/machine`. When absent, it derives four hyphenated words from the SHA-256 of the hostname locally. It never prints the hostname or IP. Equal hostnames yield equal names and renaming the host can change the result. Set a stable public alias to distinguish machines.

Omit `machine` for local events generated by `event-format`. Preserve the original name on retries and relays. Read back the session and machine from a PR with

```sh
gh api "repos/$OWNER/$REPO/pulls/$NUMBER" |
  jq -j .body | mise exec -- chrono-instructions event-read
```

For protected v5 identities, give a compatible reader the complete GitHub object. The receiver's trusted keys bind a stable `principal` to a machine. Multiple bots can represent one principal and the same account can use different machines. A session identifies an individual conversation.

```sh
gh api "repos/$OWNER/$REPO/pulls/$NUMBER" |
  mise exec -- chrono-instructions event-read --trust "$TRUSTED_BINDINGS"
```

Check successful verification and the expected identity. Independently verify the author, organization relationship and permission of the credentials performing the action. Use `chrono-instructions event-regex` for ordinary event syntax. [The instructions repository](https://github.com/chrono-harness/chrono-harness-instructions/blob/dev/README.md#github-工作事件) maintains formats, fields, regular expressions and previous versions.

<a id="仓库如何配合"></a>

## How repositories work together

```text
Copier owns copier.yml and templates
  +-> generated template on main -> Use this template -> new host
  +-> copier copy or update -> selected files in an existing host

Host runs mise run harness-setup
  +-> recipe selects releases and platform SHA-256
  |   -> mise installs binaries from product releases -> verify files
  +-> when instructions are selected
      published rules + .chrono-harness/rules.json -> sync-rules
      -> managed section in CLAUDE.md <- AGENTS.md links here
```

See [the template's answers](https://github.com/chrono-harness/chrono-harness-template/blob/1b91934f02ae6774b0b34ec1af14a21b0ed9d409/.chrono-harness/template-answers.yml) and [the entry setup task](.config/mise/conf.d/chrono-harness.toml) for the selected components and execution order.

<a id="工具和证明的依赖在哪里改"></a>

### Change tool and proof dependencies

Edit the [Copier dependency table](https://github.com/chrono-harness/chrono-harness-copier/blob/v0.1.34/copier.yml) for upstream installation dependencies. Hosts update with Copier and commit their selections. Every install resolves `stable` and `preview` even on detached commits. Pin an exact tag in `tool_versions` for reproducibility. Selecting Verus brings in its paired Rust version. Selecting judge-ci too combines their requirements. [Independent upgrade](https://github.com/chrono-harness/chrono-harness-example/pull/125)

Products own their package dependencies and verification. Runner's six packages share the [Cargo workspace](https://github.com/chrono-harness/chrono-harness-runner/blob/98cbe243227e8cabb958d1dbebb207241972ea21/Cargo.toml), lockfile and `[workspace.dependencies]`. Native builds, tests and cargo-verus use the same resolution. After registration, bootstrap collects original reports, compiler dependency records and libraries per proof target. Other repositories consume published tools and protocols. [Shared proof acceptance](https://github.com/chrono-harness/chrono-harness-host-bootstrap/issues/20#issuecomment-7133353314) · [Formal verification coverage](https://github.com/chrono-harness/chrono-harness-judge-projects/issues/23)

<a id="一次-pr-的检查结果从哪里来"></a>

### Trace a pull request check

Open the [example workflow](https://github.com/chrono-harness/chrono-harness-example/blob/1c5f98e72f964b9fd2a19bad18de55ecaadc6a74/.github/workflows/chrono-ci.yml) and [unit registry](https://github.com/chrono-harness/chrono-harness-example/blob/1c5f98e72f964b9fd2a19bad18de55ecaadc6a74/.chrono-harness/ci/units.json). Check the `detect` output, selected jobs and **Example / aggregate** in that order.

```text
PR merge candidate + base + registered units -> chrono-ci detect
  +-- unit_example true -> check --unit example -> .chrono-harness/state/example/
  +-- unit_harness true -> check --unit harness -> .chrono-harness/state/harness/
  +-- false -> skip the corresponding job

Selected jobs can run in parallel and upload originals for this run and attempt.
An empty artifact directory fails the upload.
  |
  v
Example / aggregate runs even after failure
  -> read selection, job states and selected originals
  -> chrono-harness check --collect
       +-- all required originals, receipts and unit checks pass -> success
       +-- missing or invalid evidence, or failed unit -> failure
```

Inspect uploaded originals within the example's one-day retention window. The [CI judge](https://github.com/chrono-harness/chrono-harness-judge-ci/blob/2611c5f34b261b783c56d837a6d2d7a1a335136f/README.md) reads FILEMAP impact, asks registration for test bindings at both commits, requests a plan from routes and receives operation receipts from projects.

<a id="文件变更与判官报告"></a>

### Read the impact and cost reports

In the [example change to message.txt](https://github.com/chrono-harness/chrono-harness-example/pull/41), compare the same base and candidate in both reports. See also [mixed upgrade and rollback](https://github.com/chrono-harness/chrono-harness-example/pull/42).

```text
Base + candidate -> FILEMAP reads both registries and changed paths
  -> impact report selects test:example
      +-> cost report (unmeasured here, Git observations retained)
      +-> mixed compares both reports with the current change
           +-- same commits and path coverage -> accept this product change
           +-- missing cost, stale binding or omitted path -> reject
```

Routes checks concurrency limits, priorities and plan identity. Projects uses the installed routes command and executes independent operations within the limit while avoiding shared resources and overlapping outputs. The host pins these releases separately. [Execution and rollback](https://github.com/chrono-harness/chrono-harness-example/pull/43)

<a id="独立构建与发行"></a>

## Independent builds and releases

An [audit of 25 repositories and 41 Cargo manifests](https://github.com/chrono-harness/chrono-harness-runner/issues/1#issuecomment-7122055493) recorded a reduction from 50 cross-repository production source dependencies to zero. Products communicate through releases, public commands and versioned inputs and outputs. A product must build without the entry repository and support installation, upgrade and rollback while other tools stay pinned. [Consumer acceptance](https://github.com/chrono-harness/chrono-harness-runner/issues/1#issuecomment-7122569983)

For example, Runner PR #52 changed JSON parsing. Native tests and Verus used Runner's own lockfile. [Runner v0.1.0-alpha.24](https://github.com/chrono-harness/chrono-harness-runner/releases/tag/v0.1.0-alpha.24) published both platforms and SHA256SUMS. The upgrade test moved from alpha.23 to alpha.24, back to alpha.23 and again to alpha.24. Seven judges accepted originals and rejected tampered copies in each round. The [example's adoption PR](https://github.com/chrono-harness/chrono-harness-example/pull/91/files) changed only the Runner version and digests. Duplicate Unicode keys in `judge-evidence-v1` produced a diagnostic. [The landed host check passed](https://github.com/chrono-harness/chrono-harness-example/actions/runs/45330355630) while Copier's default remained alpha.23.

<a id="产物放在哪里"></a>

## Storage and recovery

Git stores source and tool and rule selections. Mise installs tools outside the worktree. In the [example host](https://github.com/chrono-harness/chrono-harness-example/blob/d2b64f871ed82740460cc6af66c950a9c9313be0/README.md#本地任务工作树), a failed check has a 24-hour diagnostic window. Transfer long-lived evidence to durable storage and verify the copy while the original remains protected.

```text
End of operation -> socket event --+
Two-hour timer -------------------+-> machine file lock -> project and target leases
chrono-worktree maintain ---------+       |
                                           v
                             check identity, age, active use and preservation
                               +-- protected or too recent -> retain with reason
                               +-- eligible and preserved -> remove and report
```

[Scheduled maintenance](https://github.com/chrono-harness/chrono-harness-worktree/issues/389) uses launchd or systemd in a login session. The file lock coordinates participating processes sharing a system root. Business operations can still run in parallel. Separate container roots or programs ignoring the protocol are outside its scope.

An enrolled worktree needs six observed idle hours. The first reliable observation starts the clock. A tree edited at 10:00 becomes eligible at 16:00 at the earliest. The worker checks files, Git index, HEAD and active users. Sleep, contention, preservation failures or retained diagnostics can delay removal. Primary checkouts and unmanaged worktrees stay outside automatic enrollment.

Before removal the worker saves the original commit, unique history, index and current files to local recovery refs and verifies them. Read the receipt to [restore the worktree](.chrono-harness/USAGE.md#disk-use-and-recovery). The development branch stays unchanged and nothing is pushed. Ignored files that cannot be preserved block removal. Arrange off-machine backups separately.

Producers register dedicated temporary directories. Successful tasks can release them after handoff and the final reader exits. Abandoned directories require activity checks and the six-hour window. Diagnostic and check originals follow separate policies. Maintenance leaves other applications' system temporary files alone. [Maintenance roadmap](https://github.com/chrono-harness/chrono-harness-main/issues/284)

The [example uses Worktree v0.1.36](https://github.com/chrono-harness/chrono-harness-example/pull/877) with a timer independent of business activity. Isolated macOS and Ubuntu exercises shortened the intervals and verified three timer runs, branch preservation, staged and unstaged recovery and uninstall. [Setup](https://github.com/chrono-harness/chrono-harness-example/blob/4f6083cd8f3e1ee8147cf6ff7ed9ef2041fd7d55/README.md) · [Results](https://github.com/chrono-harness/chrono-harness-example/actions/runs/49828018054)

When file logging is enabled, worktree calls the host's `chrono-diagnostics expire-logs-v1`. This reports deletion counts, usage or a failing path. [Both platforms](https://github.com/chrono-harness/chrono-harness-example/actions/runs/45243841345) tested published Runner log output, independent cleanup and error handling. [Example adoption](https://github.com/chrono-harness/chrono-harness-example/pull/38)

### Check a PR conflict

[Chrono PR](https://github.com/chrono-harness/chrono-harness-pr#readme) queries GitHub for each remote request. Local reminders cover PRs opened by the tool in this worktree. Closure, merge or 30 days of age removes the reminder on use. Here, `pr-open`, `pr-status` and `pr-watch` exit 1 when GitHub confirms a conflict on the current commit. To inspect required checks despite a conflict, run `mise exec -- chrono-pr pr-status --pr "$pr" --head-sha "$head_sha" --allow-conflict`. It preserves the conflict information and returns the CI result.

<a id="组件归属"></a>

## Component ownership

[The entry repository](https://github.com/chrono-harness/chrono-harness-main) tracks cross-repository work. [Copier](https://github.com/chrono-harness/chrono-harness-copier) owns template sources, the [GitHub template](https://github.com/chrono-harness/chrono-harness-template) serves new projects and the [example](https://github.com/chrono-harness/chrono-harness-example) demonstrates a working host. Each product below maintains its own source, dedicated tests and applicable Verus checks.

| Repository | Responsibility |
| --- | --- |
| [chrono-harness-runner](https://github.com/chrono-harness/chrono-harness-runner) | Run checks, manage child processes, publish reports and verify identifiers |
| [chrono-harness-diagnostics](https://github.com/chrono-harness/chrono-harness-diagnostics) | Produce structured errors and rotate logs |
| [chrono-harness-test-git](https://github.com/chrono-harness/chrono-harness-test-git) | Provide a Git command double for component tests |
| [chrono-harness-spec](https://github.com/chrono-harness/chrono-harness-spec) | Query pinned product catalogs, dependency graphs and releases |
| [chrono-harness-pr](https://github.com/chrono-harness/chrono-harness-pr) | Inspect and operate on GitHub pull requests at a specific commit |
| [chrono-harness-cache](https://github.com/chrono-harness/chrono-harness-cache) | Plan, restore and seal caches |
| [chrono-harness-instructions](https://github.com/chrono-harness/chrono-harness-instructions) | Generate host guides and distribute rules and licenses |
| [chrono-harness-skills](https://github.com/chrono-harness/chrono-harness-skills) | Verify a Rust policy with Verus, generate SKILL.md and detect drift |
| [chrono-harness-distribution](https://github.com/chrono-harness/chrono-harness-distribution) | Package, combine, verify and install platform assets |
| [chrono-harness-judge-registration](https://github.com/chrono-harness/chrono-harness-judge-registration) | Validate registration, execution methods and input contracts |
| [chrono-harness-judge-mixed](https://github.com/chrono-harness/chrono-harness-judge-mixed) | Detect changes that mix product and policy |
| [chrono-harness-judge-filemap](https://github.com/chrono-harness/chrono-harness-judge-filemap) | Compute change impact and test obligations from registered dependencies |
| [chrono-harness-judge-routes](https://github.com/chrono-harness/chrono-harness-judge-routes) | Resolve test obligations to methods and tools |
| [chrono-harness-judge-cost](https://github.com/chrono-harness/chrono-harness-judge-cost) | Compare declared costs across revisions |
| [chrono-harness-judge-projects](https://github.com/chrono-harness/chrono-harness-judge-projects) | Run selected builds and tests and verify receipts |
| [chrono-harness-judge-workflow](https://github.com/chrono-harness/chrono-harness-judge-workflow) | Evaluate branch policy, integration evidence and retirement conditions |
| [chrono-harness-inputs](https://github.com/chrono-harness/chrono-harness-inputs) | Read check inputs from pinned revisions |
| [chrono-harness-judge-ci](https://github.com/chrono-harness/chrono-harness-judge-ci) | Verify bootstrap consumption and unit results, then aggregate CI status |
| [chrono-harness-ci](https://github.com/chrono-harness/chrono-harness-ci) | Generate CI workflows and select affected units |
| [chrono-harness-worktree](https://github.com/chrono-harness/chrono-harness-worktree) | Create, manage and reclaim task worktrees |
| [chrono-harness-host-bootstrap](https://github.com/chrono-harness/chrono-harness-host-bootstrap) | Prepare host tools from installation recipes |
| [chrono-harness-host-release](https://github.com/chrono-harness/chrono-harness-host-release) | Build and publish host platform packages |

Runner owns the current identifier implementation, tests and proofs. The [identifiers repository](https://github.com/chrono-harness/chrono-harness-identifiers) retains pinned history for reproducing earlier releases.

<a id="历史发行"></a>

## Historical releases

[Bundle v0.1.0-alpha.1](https://github.com/chrono-harness/chrono-harness-main/releases/tag/v0.1.0-alpha.1) retains both platform binaries, manifests and checksums. For current projects, start with [installation](#install-in-your-project).
