# Work in the Chrono Harness entry repository

[简体中文](USAGE.zh-CN.md) · [Setup](#setup-and-version-selection) · [Checks](#checks-and-queries) · [Recovery](#disk-use-and-recovery)

Use this repository for project-wide requests. Implement and verify changes in the [owning repository](../README.md#component-ownership). Development targets `dev` and stable releases use `main`. See the [contribution guide](../docs/contributing.md).

## Setup and version selection

From the root of a fresh checkout with mise installed, run

```sh
mise trust
mise run harness-setup
```

[Template answers](template-answers.yml) and the [installation request](installer/request.json) select `stable` for all 21 listed commands, including `chrono-harness`. Each setup resolves the latest public stable release for each command. Compare the saved versions and digests when local and CI runs take place at different times. The [mise recipe](../.config/mise/conf.d/chrono-harness.toml) separately pins `chrono-spec` and verifies the platform asset's SHA-256. CI calls the same installer through [bootstrap.sh](ci/bootstrap.sh).

Use `tool_versions` for per-tool choices of `stable`, `preview` or a full release tag. For a single run, use `CHRONO_TOOL_CHANNEL=preview mise run harness-setup`. You can substitute `stable` or a full `v` tag. Run ordinary setup again to restore saved choices. Branches, tags and detached checkouts behave alike. Dynamic selections and both platform digests go to `.chrono-harness/state/tool-selection/versions.toml`. Mise reads the resulting download configuration from `.config/mise/conf.d/selected-chrono-harness.toml`.

Setup refreshes the [English root guide](../CLAUDE.md). See its [Chinese counterpart](../CLAUDE.zh-CN.md). In [rules.json](rules.json) use `all` with `exclude`, `only` with `include`, or `off` to disable inheritance.

## Checks and queries

Register files, owners and direct dependencies in [FILEMAP.json](FILEMAP.json). Declare operations in [projects.json](projects.json). A new file without registration fails the check.

| Task | Command | What to inspect |
| --- | --- | --- |
| Check a committed candidate | `mise run harness-check` | Local and GitHub checks compare fixed commits. Guide, rule selection and installation changes select `test:host-installation`, including `chrono-instructions rules --host-root .`. Reports and receipts go under `.chrono-harness/state/`. |
| Browse capabilities | `mise exec -- chrono-spec list` | [Catalog and graph queries](../spec/graph.md) and [delivery records](../spec/versions.md) come from [Chrono Spec](https://github.com/chrono-harness/chrono-harness-spec). |
| Validate the entry catalog and product pins | `mise run spec-check` | Investigate any reported repository or condition at its source. |
| Inspect a pull request | `mise exec -- chrono-pr pr-status --pr NUMBER --head-sha SHA` | Replace the placeholders with the PR number and full head commit. Follow up on related reminders returned by PR operations. |

### Compare downloaded unit reports

Run from the installed primary checkout or an enrolled worktree with matching registrations. Give `gh` read access to the target run. Replace the three values with the repository, run ID and collection attempt you are investigating.

```sh
CHRONO_TRACE_REPOSITORY=chrono-harness/chrono-harness-ci \
CHRONO_TRACE_RUN=51555152660 CHRONO_TRACE_ATTEMPT=1 \
mise exec -- chrono-worktree use --operation trace.acceptance
```

Read the process `stdout` under the reported `managed_process_original.path` on the coordinator. Check the joined process, exit, repository, run and attempt. Read `status`, `diagnostics`, each unit's `report_bytes_equal` and the separate aggregate judgment. A missing producer archive can yield exit 0 with a gap. Equality only establishes that the two reports agree. Save needed conclusions and unique evidence separately and verify the handoff.

Worktree binds this operation to a fresh directory in `operation-runs/`. The CI reader normally removes its downloads on return. Existing maintenance handles leftovers after six idle hours and the applicable retention window (24 hours for failed or interrupted operations). Check `artifact_directory.handoff` and the later producer receipt separately. Unregistered historical downloads retain their original owner. After changing a scoped host's cleanup policy, verify the new policy digest and reinstall the scope as described below.

## Sync the primary checkout

With Chrono Worktree v0.1.37, run `mise exec -- chrono-worktree sync-default --host-root .` from either checkout root at task start and handoff. A successful remote-branch `start` already checks the default branch. A successful `finish` does so after releasing its leases, except with `--artifacts-only`. Use the sync result from that operation when it covers the same event.

Worktree reads the primary checkout's committed [remote configuration](worktree.json) and verifies the branch and commit advertised by `origin`. Only a clean, idle primary checkout can switch to an available local default branch and fast-forward. Check `default_branch_sync.status` and `reason` even on exit 0. For `skipped`, preserve the work and inspect the reason. After a sync, verify the primary branch and commit against the remote and confirm the task checkout's HEAD stayed put.

Chrono PR v0.3.0 checks GitHub directly. Keep stdin disconnected and use the existing gh credentials. Local `pr-merge-watch` can request a sync after confirming a merge into GitHub's current default branch. It skips sync in CI, on hosts without a Worktree registration, when sync is disabled or when the remote does not match the repository. A confirmed merge can still exit 0 if sync fails. Inspect the two results separately.

## Disk use and recovery

On a primary local checkout, setup installs a [pinned maintenance worker](maintenance-worker.toml) that runs every two hours. CI and linked checkouts skip service installation. `CHRONO_WORKTREE_TIMER=off mise run harness-setup` skips installation once. Existing services keep running. Remove this repository's service with `mise exec -- chrono-worktree host-maintenance-uninstall --host-root . --label-prefix chrono.worktree`.

Use `mise exec -- chrono-worktree status` to inspect registration and leases. After [six idle hours](cleanup.json), the next successful run preserves eligible linked worktrees before removal. Active users, protected originals or uncertain identity defer removal. Read-only access requires a registered lease to be visible.

### Include other checkouts in the scheduled inventory

On the trusted primary, set `CHRONO_WORKTREE_SCOPE` to the absolute path of an operator-controlled local file when running `mise run harness-setup`. Without this setting a fresh installation keeps the single-clone schedule. Start with discovery only. Replace the example path with a physical directory dedicated to the project.

```json
{"schema":"chrono-worktree-scope/v1","roots":["/work/project"],"owners":[]}
```

An empty owner list runs discovery and publishes the receipt. To authorize cleanup, select each trusted primary explicitly, including the entry checkout if applicable. Include its linked locations in the scan. Follow the [Worktree registration contract](https://github.com/chrono-harness/chrono-harness-worktree/issues/413) for directory identities and policy digests. Keep local paths and device IDs outside the repository. A matching remote alone cannot establish trust.

For a primary with this host's [retention policy](retention.json), the owner can select `expire_local_check_slots` from [the maintenance request](maintain-checks.json) and `expire_collection_baselines` for interrupted collections. Both choices apply only to that primary. Check the round's `maintenance_scope`, each owner receipt and any incomplete measurement. Compare remaining usage with the same measurement method.

A live Git worktree outside the scan blocks its owner. An excluded historical enrollment appears under `worktree_status.namespace_issues` in the owner's receipt. The round remains incomplete and dependent retention is deferred. Check `producer_drains` for independent actions and read the referenced receipt for each directory's disposition. Keep unresolved records and their originals.

For a verified external Git attachment without enrollment, set `"read_only_companions":true` at the top level of the scope. The installed worker verifies the scope digest. If these are the only gaps, `maintenance_scope.managed_success` can be true while `complete` remains false. Inspect `owners[].inventory.read_only_companions` and the original inventory. An unpinned scope run still reports incomplete coverage as a failure. Both modes perform the authorized maintenance. Neither imports external checkouts.

If both the checkout and Git registration have disappeared, follow [Worktree's scoped maintenance guide](https://github.com/chrono-harness/chrono-harness-worktree/blob/v0.3.1/README.md#maintain-several-clones). List the exact absolute path and the SHA-256 of the original ledger in the owner's `historical_absences`. Omit `retire_registration` for observation only. Set it to `true` on an individual item to transfer the verified registration to history. Check `historical-retirement`, the `retired` or `already-retired` action and the digest of `handoff.path`. This preserves failures and unknown task results. Keep the same selection for recovery and a worker that understands retired records. Use a new address for future work.

Use the same file on reinstall. Before changing it or returning to single-clone maintenance, uninstall the current service with the command above. Then run setup with the new selection. Verify the effective scope and the next scheduled receipt.

### Restore a checkout and maintain check results

To recover, read `source_preservation` in the receipt. Local `retained/` refs preserve the original commit (`original_ref`), index (`index_ref`) and working files (`retained_ref`). Follow the [recovery example](https://github.com/chrono-harness/chrono-harness-example/blob/4f6083cd8f3e1ee8147cf6ff7ed9ef2041fd7d55/README.md#L50) in an empty directory. Verify `git status`, staged and unstaged differences, and untracked files. The original development branch stays in place.

Setup initializes the [retention policy](retention.json) only if missing. Registered check originals and diagnostics have a 24-hour window from creation. Transfer anything needed longer to durable storage and verify that recipients can read it.

Run `mise run harness-maintain-checks` in the checkout that produced the originals. Runner uses the [maintenance request](maintain-checks.json) to check references, readers and handoffs in `.chrono-harness/state/collection/check.json` before reclaiming eligible objects. Check accounting errors, protection reasons and bytes removed. Zero bytes can mean an active reader, an unexpired window or mismatched registration. Measure free space on the volume because APFS can share blocks.

For automatic expiry on fully handed-off linked checkouts, set `"expire_linked_check_slots":[".chrono-harness/state/collection/check.json"]` on their scope owner. Inspect each source's `local_check_slots` in `complete_inventory`, then check subsequent disposal receipts. Release of a successful slot does not establish checkout removal. Other retained or undeclared files can still block removal.

Check `held_cache_roots` for directories deferred because they still contain enrolled originals. Independent directories can be reclaimed in the same round. If a slot reports `not-established`, keep the evidence and inspect its reason. A Git query that runs out of file descriptors leaves the result unknown. Check the installed Runner version before repeating maintenance.

For a diagnostic that must survive the checkout, use [Runner's handoff protocol](https://github.com/chrono-harness/chrono-harness-runner/blob/v0.3.1/README.md). With the trusted Runner in the source, keep the `check-handoff` session open while the recipient stores the slot, report and all sealed members in a separate physical directory per generation. Keep paths relative to that directory. Verify bytes, read the original failure there and switch readers. After the old readers exit and the window expires, save and submit the exact `release-preserved` request. If interrupted, verify the outcome and resume with that request. Keep the original failure status and check later source reclamation separately.

Expiry sets eligibility. Unscheduled checkouts need the maintenance command. Producers retain responsibility for historical downloads, independent clones and unregistered originals. Before removing a linked checkout, inspect the common Git directory, leases, unique commits and failure evidence. A Git directory holding other repositories must stay protected.
