# SPEC catalog and dependency graph

[中文](graph.zh-CN.md) · [Catalog](catalog.json) · [Release queries](versions.md) · [Component ownership](../README.md#component-ownership)

<a name="spec-目录与依赖图"></a>

Use the catalog to find what a product promises. To check what actually ran, [trace a criterion to the original report](#trace-a-criterion-to-the-original-report). Before changing a requirement, check the [contract freeze](#contract-freeze) and the [three frozen requirements](#frozen-requirements).

Run `mise run spec-check` in the entry repository to validate the [pinned product index](sources.json). The check covers the entry commit and the hosts listed in the index. If a binding is invalid or a source is missing, use the repository and criterion in the diagnostic to find the responsible source. The tool repository maintains the [catalog protocol, queries and offline instructions](https://github.com/chrono-harness/chrono-harness-spec/blob/v0.1.8/docs/catalog.md).

The tool reads [catalog.json](catalog.json). The [Chinese translation](catalog.zh-CN.json) follows the same requirement IDs and order. Always take criterion identities from the canonical catalog at the commit you are checking. The identity includes a label derived from the exact criterion text, so a translation can change that label.

<a name="用生产命令查询"></a>

## Query the graph

After installing the tools in this repository, run these commands to find consumers of a rule, list the acceptance criteria for a capability and see which capabilities require it.

```sh
mise exec -- chrono-spec graph cost.measure --reverse
mise exec -- chrono-spec graph ci/collect-original-reports --relation acceptance
mise exec -- chrono-spec graph ci/collect-original-reports --reverse --relation requires
```

If a short name is ambiguous, choose the full identifier from the diagnostic. Read `gaps` first. Follow each returned edge’s `source` to its owner. A reverse query traverses the same edges in the opposite direction. Registration establishes the relationship. To verify actual use, check execution receipts.

The query reads registrations at fixed commits for the entry repository and the repositories in `hosts`. The [installation request](../.chrono-harness/installer/request.json) selects `chrono-instructions` for the entry guide. For the external English snapshots, the [index](sources.json) selects `chrono-provider-instructions` through `provider_instructions`. [Mise](../.config/mise/conf.d/chrono-harness.toml) pins this reader independently to v0.1.24. Updating the entry guide leaves that pin in place. Each path checks its own rules, selection and guide digests. Recheck the rule version when changing snapshots. Preserve errors for a missing tool or a guide mismatch.

### Compare the plan with the run

In the repository that changed, set `BASE` and `HEAD` to the full baseline and candidate commit IDs. Predict which tests the change selects. After the run, set `REPORT` to the original check report and compare the actual order of operations.

```sh
mise exec -- chrono-spec plan --base "$BASE" --candidate "$HEAD"
mise exec -- chrono-spec plan --report "$REPORT"
```

On exit 1, only operations in `order` may proceed. Exit 2 indicates invalid input. A `matched` result confirms agreement with the plan. Read `execution_status` for the outcome. Use explicit `graph` or `plan` fragments to check independent relationships supplied externally.

### Find a failure or input in GitHub Actions

With read access to Actions, supply the repository, run ID and collection attempt. Add `--failure-id` or `--input` with the relevant identifier to trace a failure or input back to its source.

```sh
mise exec -- chrono-spec trace --repository "$REPO" --run "$RUN" --collection-attempt "$ATTEMPT"
```

Check contracts and consumers in `catalog.entries`, then check the operations, original production attempt and judgment in the trace. A standalone report has no aggregate copy. If parts are missing, use only what you can verify. When a judge rejects a request before launching a process, `trace.status` can be `resolved` with an empty operation list. Read the original judgment in `judgment.failure`.

### Decide whether evidence applies

Use `assess` to check original records, counterevidence and corrections for a particular claim and purpose. Use `decide` to compare combinations that could affect an action within the same measured window. An explicit results table with `scope_source=caller-table` is for comparison only. When the receiver must authorize the scope, supply rules and verify `scope_source=receiver-grant`.

| Result | What to do |
| --- | --- |
| `stop` | Stop refining the question within the verified scope and level of detail. |
| `acquire` | Review which fact distinguishes the choices and what it costs to obtain. |
| `hold` | Check the gaps and the conditions for reopening the decision. |

Use `adoption` to verify the release artifact and the executable the host process actually used. For input contracts and external assumptions, see the v0.1.8 references for [graph queries](https://github.com/chrono-harness/chrono-harness-spec/blob/v0.1.8/docs/catalog.md) and [release queries](https://github.com/chrono-harness/chrono-harness-spec/blob/v0.1.8/docs/versions.md).

<a name="从一条验收条件追到运行原件"></a>

## Trace a criterion to the original report

After a rerun, a maintainer needs to decide whether a unit report can be reused. Start in the entry repository. Read the criteria, explanation and evidence links for the pinned version.

```sh
mise exec -- chrono-spec show ci/collect-original-reports --format text
```

Find the criterion requiring the downloaded unit report to match the producer’s original report byte for byte. Record the product commit from the index, the capability ID and the exact criterion text. Versions can split or reorder criteria, so a position alone cannot identify the same claim. Follow the evidence links to the run and check the originals.

```mermaid
flowchart TD
    I["Pinned index"] -->|Product commit| S["One criterion in the CI catalog"]
    S -.->|Evidence link| R["Host run, candidate and unit"]
    R --> J["Final status of the latest job"]
    R --> P["Original production attempt and published digest"]
    P --> U["Original report in the unit archive"]
    R --> G["gather.json in the aggregate archive"]
    G -->|Manifest digest| M["manifest.json"]
    M -->|Path and digest of the unique entry| D["Downloaded copy"]
    U --> C["Maintainer compares lengths and digests"]
    D --> C
    C --> B["Do the report bytes match for this collection?"]
    J --> V["Verify the unit result and other prerequisites"]
    P --> V
    M --> V
    D --> V
    V -->|Collection judge result| A["check.json at the root of the aggregate archive"]
```

1. **Identify both attempts.** Within the same repository, run and candidate, check the [latest job and the attempt that produced the artifact](https://github.com/chrono-harness/chrono-harness-ci/blob/b3196f98e504d693ee3e3d77c8cb1bfb55e0b256/crates/ci/src/gather.rs#L1934) separately. A rerun can reuse a successful artifact from an earlier attempt. Use the production receipt to identify the original. Substituting the latest attempt number in its path can select the wrong file.
2. **Compare the bytes.** Check each archive against its platform digest. In the aggregate archive, verify the manifest against `manifest_sha256` in `gather.json`. Find the unique entry for the unit and check its path and SHA-256. Compare the downloaded copy’s length and digest with those of the original report in the unit archive. An archive and the files inside it have separate digests. [CI also checks the digest in the production receipt](https://github.com/chrono-harness/chrono-harness-ci/blob/b3196f98e504d693ee3e3d77c8cb1bfb55e0b256/crates/ci/src/gather.rs#L2171).
3. **Read the judgment.** The [collection judge](https://github.com/chrono-harness/chrono-harness-judge-ci/blob/e938749b8d2c798d2ce19c1a63678a861e99dbd7/crates/judge-ci/src/collect.rs#L755) checks the pinned endpoints, the plan and result coverage. Read the judgment at the root of the aggregate archive separately.

In the [example run](https://github.com/chrono-harness/chrono-harness-example/issues/814#issuecomment-7653499924), both reports were 2,309,761 bytes and their digests matched. Both jobs returned `success`. Collection returned `gathered-unjudged`, and the aggregate report returned `warn`. The comparison establishes byte equality for that unit in that collection only. Reading legacy inline reports, diagnosing failures and [reuse across attempts](https://github.com/chrono-harness/chrono-harness-ci/issues/75#issuecomment-7240389595) each need their own evidence.

<a name="哪些关系要无环"></a>

## Which relationships must be acyclic?

Read the diagram in order of lookup and data flow. Each repository maintains its own facts. The entry repository pins product versions. Decide which question an arrow answers before checking for cycles.

| Question | Source and relationship | How to handle cycles |
| --- | --- | --- |
| What does a product require? | In the product catalog, `requires` points to direct prerequisites. Use `needs` to find prerequisites and `impact` to find consumers. | Prerequisites in one pinned index must be acyclic. Reverse traversal adds no dependency. |
| Who must finish first? | Hosts register inputs, operations and deliverables. Executors record the actual versions, stages and instances. | Check all actual waits together, including waits across stages. A released tool can check a later candidate. If two operations each await the other’s output, extract contracts or libraries each can use independently. |
| Which conclusion can I reuse? | Trace every premise to an original record from a source authorized to establish that fact. Limit the conclusion to the relevant object, version, time and purpose. | Derivations must be acyclic. A passing test covers only the inputs it exercised. A formal proof covers only its proposition under its assumptions. External files still need bindings. |
| Where can I read more? | Documentation, rules, source and issues link to definitions or evidence. | Cross-references may point both ways. A reference alone creates no scheduling dependency and establishes neither execution nor adoption. |

<a name="何时结束追查"></a>

## When to stop investigating

List the outcomes that would change the action. Stop refining the question when all remaining possibilities, including combinations, lead to the same action. Otherwise obtain the easiest fact that distinguishes the choices.

- **Agreement.** Record the scope. Stop here for a question about report bytes alone. Before allowing an operation to proceed, read every other required judgment.
- **Conflict.** Reject a file bound to the wrong object or with different contents. Preserve the first discrepancy. Later expiry of the original leaves the counterexample in force.
- **Missing evidence.** Identify the missing original and what to check when it becomes available. A missing required input fails a current collection. A historical review stays unknown. Independent work continues.
- **Transient read failure.** Retry only with fixed inputs, safe replay and room in the original budget. After a successful check, end this diagnosis. Return recurring failures, cumulative delays beyond the host budget or any integrity loss to the owner. Reaching a deadline cannot satisfy an evidence requirement.

<a name="冻结契约"></a>

## Contract freeze

An agent changes the return value on failure and edits the acceptance criterion to expect the new value. Tests pass, yet the caller still depends on the original behavior. To protect the caller across handoffs, a maintainer can freeze the requirement in advance or freeze the interface file and acceptance examples that record the return value separately.

Each host selects its own targets. Confirm that local checks and CI use a version containing [registration judge PR #354](https://github.com/chrono-harness/chrono-harness-judge-registration/pull/354) and actually compare the registrations at both endpoints. The entry repository’s earlier pin, v0.1.48, rejects the new field. See [release and adoption progress](https://github.com/chrono-harness/chrono-harness-main/issues/232).

Add the following field to the root object of `.chrono-harness/FILEMAP.json`. Keep existing file registrations and freeze entries. This example freezes only the behavior, acceptance list and prerequisites of `main/behavioral-acceptance`. Other requirements, evidence links and implementation remain editable. To freeze an entire file, supply only `path`. The path must be relative to the host root and the target must already be registered.

```json
{
  "contract_freeze": [
    {"path": "spec/catalog.json", "requirement": "main/behavioral-acceptance"}
  ]
}
```

1. **Freeze.** Run the host’s registered checks on an isolated candidate. Here, run `mise run harness-check`. On first registration the judge checks that exactly one target exists. Protection begins when the declaration lands on the target branch and becomes part of the baseline.
2. **Take over the work.** Read the baseline list first. Change the implementation and run the existing behavior tests. If you see `E_CONTRACT_FREEZE`, locate the change by path and ID, preserve the contract and correct the implementation. Removing the declaration, changing the path or editing tests in the same change cannot lift protection.
3. **Evolve the contract.** If the requirement genuinely changes, first check any authorization it requires. Add `"thaw": {"reason": "Split two failure cases", "impact": "Callers must handle two return values separately"}` to the same entry while keeping the contract intact. Let that change merge separately. Then update the contract, migrate callers and tests, and remove `thaw` during migration to freeze it again. Leaving `thaw` in place keeps the target thawed. Two commits in one PR still use the original baseline.

The judge checks only explicitly registered files or requirements. It cannot infer interface semantics from the implementation or establish whether a reason for thawing is true. For a cross-repository interface, the producer freezes the definition. Callers continue to test the behavior of the version they actually use. See the [full registration contract](https://github.com/chrono-harness/chrono-harness-judge-registration/blob/169fc7fc7ac351ec03513d0264ae16aef502dc56/README.md#冻结契约).

## Frozen requirements

The [host’s freeze list](../.chrono-harness/FILEMAP.json) protects the behavior, acceptance criteria and prerequisites of the three requirements below. The canonical catalog keeps their original Chinese text so the protected values and criterion identities remain intact. The English descriptions and numbered criteria below follow the original order. Use the linked originals for checks and bindings.

### Dependency admission

[Original requirement `main/dependency-admission`](catalog.json#L99-L108) · [Decision #277](https://github.com/chrono-harness/chrono-harness-main/issues/277)

All components in the organization, templates, generated configurations and check entry points apply the same decision. Choose what to install separately from checking whether the host has the required capabilities.

1. For every direct and indirect dependency on developer machines and in CI, declare the minimum version based on the features actually used. A stored machine fingerprint, exact version, full version string or equivalent installation identity must never disqualify a dependency that meets the requirements.
2. Retain download checks, build lockfiles and evidence from the current execution for their intended purposes. Never use them to reimpose restrictions on local dependencies. Record the specific cause when a required feature is missing or execution fails.
3. Thawing, replacing, deleting or relaxing this requirement requires separate, explicit authorization from the decision maker covering this requirement and the scope of the change. Keep it frozen unless the original authorization can be verified. Ordinary task authorization, upgrades, approvals, passing checks and a stated reason for thawing do not grant this permission.

### Downstream upgrades

[Original requirement `main/downstream-upgrades`](catalog.json#L111-L119) · [Decision #274](https://github.com/chrono-harness/chrono-harness-main/issues/274)

Product repositories independently verify and publish their own versions. Each downstream project decides whether and when to upgrade, which version to adopt and how to verify it.

1. An upstream release must neither dispatch upgrade tasks downstream nor open adoption PRs on behalf of consumers. Downstream projects can keep their current version or choose their own update policy.
2. Even when downstream projects have yet to upgrade, run or report back, the publisher can promote a release independently using its own repository checks, preview commit and applicable artifacts. The publisher neither reads downstream state nor collects adoption receipts to make that decision.

### Temporary directories

[Original requirement `main/temporary-directories`](catalog.json#L122-L131)

For each task or session, the producer allocates a separate directory under a dedicated temporary root and never reuses it. Track ownership, active use, retention periods and storage usage by directory. Recover from interruptions and clean up by directory. Put artifacts with different retention conditions in separate directories.

1. As a directory grows from one file to many, the number of lifecycle registrations stays independent of the file count. Do not register individual members, generate file lists or compute content digests for cleanup. Actual deletion and measurement may traverse the members.
2. Concurrent tasks must avoid overwriting one another’s work. After success, reclaim the whole directory once the last consumer has exited and handoff is complete. After failure or interruption, retain originals needed for diagnosis by directory within a finite retention window. The maintenance entry point reclaims them when obligations end and protections for active use have been lifted.
3. Act only on dedicated directories with confirmed ownership. Preserve the data if a directory is active, has been replaced, has unclear ownership or lies outside the permitted boundary. Cleanup must never follow links to delete external content. It need not automatically claim directories across mount points.
4. The respective owners manage source code, unique work, shared caches and originals that need independent handoff or recovery. Required per-file input checks, source registration and storage safeguards remain in effect.

<a name="跨仓查询的设计和验收基线"></a>

## Cross-repository query design and acceptance baseline

[Roadmap #179](https://github.com/chrono-harness/chrono-harness-main/issues/179) defines three use cases. The behavior below is their acceptance baseline. `show` reads the product catalog. `impact` traverses product prerequisites in reverse. Neither command downloads or authenticates original run records.

<a name="三个使用场景"></a>

### Three decisions

| Decision | Fixed inputs and manual checks | Expected result and counterexample |
| --- | --- | --- |
| A contributor selects checks | Compare entry commits `a1d24b3` and [`f3d3448`](https://github.com/chrono-harness/chrono-harness-main/commit/f3d3448db75676267417d37d008f1ff785750033). Locate changed paths in both FILEMAPs, then inspect projects and the [actual report](https://github.com/chrono-harness/chrono-harness-main/actions/runs/48987984781). | An index change selects `test.spec` through `project:spec`. Changing only `spec/graph.md` adds no such obligation. An empty product `impact` result cannot establish that the host has nothing to run. Host registrations and judges determine the plan. |
| A maintainer investigates a failure | For attempt 1 of the example run, fix the candidate, unit, both archives and manifest. Compare originals and read the results at each layer separately. Use only authorized records. The query must never replay jobs. | Matching reports still yield an aggregate `warn` in this example. Flip one byte in a separate copy to obtain a digest conflict and the first differing position. Remove the original to obtain an unknown review result. Keep synthetic errors distinct from real run failures. For a real failure, follow the request, inputs, operation and exit status to the first verifiable cause. |
| An agent decides whether to continue | Specify actions, required evidence, deadline and acceptable risk. In a separate example, two sequential reads each have an unresolved delay of 0 or 3 seconds. Five seconds remain. | One of the four combinations takes 6 seconds and exceeds the budget. Checking each delay separately misses it. With 7 seconds left and other inputs unchanged, stop investigating latency if all combinations favor the same action. A missing mandatory digest still blocks any approval that depends on it. |

<a name="数据与权责"></a>

### Data and responsibilities

1. **Fix the question.** The consumer supplies the starting point, direction, relationship scope, version, stage, execution instance and claim. For a change, pin both endpoints. For a decision, also give permitted actions, preferences, budget and the joint range of unknowns. Record who guarantees that range. Observed entries alone cannot establish the full required set.
2. **Read the sources.** Product repositories define intent and requirements. Hosts select rules, files and operations. Input providers and executors supply observations and receipts. Collectors bind artifacts. Judges return conclusions within their scope. Products provide stable identities and explicitly map splits and merges across versions. Without a mapping, keep the original claim and never match by current array position.
3. **Evaluate each relationship.** Each edge carries both endpoints, direction, type, source version and location. Check pinned prerequisites, concrete waits and evidence derivations separately for cycles. Include cross-stage waits in one wait graph. Traverse existing edges backwards for reverse queries. For impact, compute the closure across both endpoints and remove duplicates. A derivation needs every required premise. Evaluate independent alternatives separately.
4. **Return reproducible results.** The machine output identifies the pinned inputs, matching paths, supporting and contrary evidence, gaps, owners and recovery conditions. Derive the readable explanation from the same result. Reveal only authorized locations. Diagnostics may suggest recovery or stopping. Existing entry points retain control over execution, retries, merges and releases.

<a name="复验与回退"></a>

### Recheck and roll back

Write down independent expectations for the fixed examples before comparing the program’s path, conclusion and actual judge results. Vary one input at a time, then test combinations of unknowns that change a decision. Changing read order, adding unrelated files or delivering the same input twice must leave the conclusion unchanged. For withdrawals, incorrect bindings, late counterexamples and corrections, compare each incremental update with a full evaluation of the same inputs. List any results that can no longer be verified after evidence expires.

Prefer rebuilding on demand from fixed sources. This costs time for cross-repository reads. Central storage also requires synchronization, permissions, invalidation and cleanup. Report read volume, latency, memory and the proportion of missing evidence over the same inputs and window before optimizing. If a query regresses, revert the affected tool or index version, preserve originals and resume manual checks with the existing judges. An old snapshot cannot authorize a changed object.
