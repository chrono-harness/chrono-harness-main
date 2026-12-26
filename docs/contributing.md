# Contributing to Chrono Harness

[中文](contributing.zh-CN.md) · [Project principles](project-principles.md) · [Component ownership](../README.md#component-ownership)

The [English pull request template](../.github/PULL_REQUEST_TEMPLATE.md) opens by default. To use the [Chinese template](../.github/PULL_REQUEST_TEMPLATE/PULL_REQUEST_TEMPLATE.zh-CN.md), add `template=PULL_REQUEST_TEMPLATE.zh-CN.md` to the new pull request URL's query parameters.

<a name="在-chrono-harness-组织贡献"></a>

Start in the repository that owns the behavior. Read its `AGENTS.md` for the selected rules, target branch and checks. The Instructions repository maintains the [shared conventions](https://github.com/chrono-harness/chrono-harness-instructions/blob/dev/docs/contributing.md) for issue categories, branch patterns, commits and pull request (PR) titles.

[Plan an issue](#plan-an-issue) · [Develop and release](#development-and-release-branches) · [Verify a bundle](#verify-a-bundle-promotion) · [Check deletions](#check-deletions-across-the-first-registration) · [Update the roadmap](#update-the-roadmap)

<a name="事项归属和排期"></a>

## Plan an issue

Open the product issue in the owning repository. For work across repositories, link each owner's issue from a roadmap here. Each owner implements and verifies its part. A child issue describes scope. In the body, identify which results must arrive before other work can start.

Give each contributor a result they can demonstrate. If two changes must be verified together, describe what fails when they are separated. Leave branch selection to each delivery. For example, [issue #348](https://github.com/chrono-harness/chrono-harness-main/issues/348#issuecomment-8066925928) split out [one independently usable catalog update](https://github.com/chrono-harness/chrono-harness-main/pull/349) on `feature/` while [the reader and the snapshots it validates](https://github.com/chrono-harness/chrono-harness-main/pull/351) needed joint verification on `integration/`.

If a roadmap says “use integration for every PR”, check which constraint applies to your part. Follow explicit user requirements and host protections. Where the wording only carries over the parent's choice, explain the split in your issue comment and use the branch appropriate to your change. If the expanded scope requires integration, preserve the original work and failure evidence before moving the affected changes to a fresh integration branch.

1. Choose the [enhancement form](../.github/ISSUE_TEMPLATE/enhancement.yml) for features, engineering tasks and roadmaps or the [bug form](../.github/ISSUE_TEMPLATE/bug.yml) for defects. The web form sets the primary label. Use the same `enhancement` or `bug` label through the CLI or API.
2. In every development issue, write at least one `- [ ]` task in the body, one per observable acceptance result. Use this format in all three interfaces. Roadmap items can link to the owner's issue or evidence.
3. Schedule work with a GitHub Milestone. On a roadmap, P0 means a current failure or delivery blocker, P1 a missing capability and P2 a check that depends on an upstream delivery.
4. Each agent comments when it starts, stating the part it owns. Check off each result in the original body once verified. If work remains, say what is missing and who can pick it up. Once all criteria pass, link the evidence and confirm the issue is closed as completed.

Release workflows track `release-failure` issues by run ID. Preserve the first run marker in the body so the workflow can find the issue. A successful retry of that run closes it automatically. For a fix in a later release, reference both the original failure and the successful run.

<a name="怎样用-ascii-图解释一次交接"></a>

### Explain a handoff with an ASCII diagram

Choose the diagram to match the reader's decision. For ownership, show who maintains the configuration, produces the file and reads it. For an upgrade, trace the same input before and after the change. For recovery, label each branch with its trigger and end with an observable result. A simple change with no handoff can often fit in a sentence.

For example, can this PR use an existing cost report? Follow `message.txt` through the [Example change and three rejection cases](https://github.com/chrono-harness/chrono-harness-example/pull/41).

```text
Base + candidate commits (message.txt changed)
  -> FILEMAP reads both registrations and the changed paths
     -> impact report selects test:example
        +-> cost reads the impact report -> cost report --+
        +------------------------------------------------> mixed checks both reports
                                                           |-- same commits and paths -> accept
                                                           +-- missing cost report, stale
                                                               binding or omitted path -> reject
```

Link the versions, workflow or original results next to the diagram. A reviewer can then check exactly where `mixed` would reject a report from another change.

<a name="开发与发行分支"></a>

## Development and release branches

Products follow the two long-lived branches in [Gitflow](https://nvie.com/posts/a-successful-git-branching-model/). Develop on `dev` and publish stable releases from `main`. Each product sets its own version. A bundle has a separate version and ships `selection.json` to pin its component versions. See the [product version policy](https://github.com/chrono-harness/chrono-harness-host-release/blob/dev/spec/catalog.json).

### Take a change from issue to merge

1. Before creating a worktree from the latest `dev`, [assess this delivery](https://github.com/chrono-harness/chrono-harness-instructions/blob/dev/docs/contributing.md#work-branches). Default to `feature/` for independent work. Use a fresh `integration/` branch for changes to stability, rules or gates, or work that must be verified together. In your handoff, name the changed constraint or explain which result needs both changes. Reassess whenever the scope expands or splits.
2. For issue #42, for example, use `feature/42-report-pr-conflicts` and title the fix and PR `fix(pr): stop waiting as soon as the PR conflicts`. Follow the [commit and PR conventions](https://github.com/chrono-harness/chrono-harness-instructions/blob/dev/docs/contributing.md#pr-和交付).
3. If you add, change or retire public behavior, update the owner's `spec/catalog.json` in the implementation PR. Preserve existing clause IDs. Record changed prerequisites, observable acceptance criteria and the target product version. Keep the [Chinese translation](../spec/catalog.zh-CN.json) in sync. Use [the canonical catalog](../spec/catalog.json) for criterion identities and bindings. Check the [frozen requirements](../spec/graph.md#frozen-requirements) before editing protected text.
4. Check the full scope of the candidate, including emergency fixes. Run the owner's registered checks (`mise run harness-check` here). Open the PR against `dev` and link the issue in the body. Use `Refs #42` if acceptance still depends on a push check or release.
5. After GitHub confirms the merge, verify the commit SHA that actually landed and its push checks. The [guide to run evidence](project-principles.md#how-do-we-track-progress) explains how to identify a specific attempt.

Once the change ships, use the catalog at the public release tag as the record of that version. To refresh the cross-repository view, submit the product's new pinned revision here and check the complete dependency graph. See [SPEC clauses and the index](../spec/graph.md) and [release records](../spec/versions.md).

### Choose a version and promote a preview

Compare the public API with the product's last stable release under [SemVer 2.0.0](https://semver.org/). From `1.4.2`, a compatible fix gives `1.4.3`, a compatible public addition or deprecation gives `1.5.0`, and a breaking change gives `2.0.0`. Use the largest applicable change. For `0.x` products, follow the repository's plan and document affected users, alternatives and migration steps for interface changes.

| Source | When to publish | Tag | GitHub Release |
| --- | --- | --- | --- |
| `dev` | Select a merged commit that passed the owner's registered checks. | `vX.Y.Z-alpha.N`. The release process assigns an increasing N for each preview of that target. | Public, **Pre-release** selected |
| `main` | After the registered preview checks pass, promote the same commit to `main`. | `vX.Y.Z` with the accepted preview's version core | Public, **Pre-release** cleared |

Before promotion, read the product's `AGENTS.md`, release configuration and workflow. Before dispatch, check for an existing run with the same target version and preview source. Use the registered dispatch ref and published preview tag. Verify the product's successful checks, source commit and applicable artifact digests. [Each downstream chooses whether and when to upgrade](project-principles.md#who-decides-when-to-upgrade), which version to use, how to update, where to test and when to merge. Keep adoption records downstream. Never select a preview based on downstream branches, adoption PRs or workflow receipts. A product can ship even if every consumer stays on the old version.

- **An existing run covers this target version and preview source.** Continue that run. If the wrong dispatch ref caused the failure, dispatch again with the registered ref.
- **Preview verification fails.** Fix the issue on `dev` and verify a new prerelease number. Keep published tags and assets intact. Deliver a stable fix in a new version.
- **A tag triggers the release.** The [component workflow](https://github.com/chrono-harness/chrono-harness-instructions/blob/v0.1.14/.github/workflows/release.yml) checks out the tagged commit and calls `chrono-host-release check-pushed-tag`. Before publishing a bundle, you can use the [same check](https://github.com/chrono-harness/chrono-harness-host-release/blob/v0.1.0-alpha.24/crates/host-release/src/identity.rs) in this repository's release checkout. Fetch the current `origin/dev`, `origin/main` and tag, check out the tag and run `mise exec -- chrono-host-release check-pushed-tag "$tag"`. A preview commit must belong to the history of `origin/dev`. A stable commit must equal the current `origin/main` tip. On rejection, correct the source identified in the diagnostic before continuing.

<a name="核对一次组合版晋升"></a>

### Verify a bundle promotion

Use Git and an authenticated GitHub CLI in this repository. The example checks [the preview](https://github.com/chrono-harness/chrono-harness-main/releases/tag/v1.1.0-alpha.1) and [the stable bundle with two-platform verification](https://github.com/chrono-harness/chrono-harness-main/releases/tag/v1.1.0). Substitute another published pair to audit a different release.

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

Both tags should resolve to the same commit (`27daacdae4ec41a0afcc1645979f848fc619036c` for `v1.1.0`). Each ancestry check should exit 0. A later merge can move `main` forward, so this historical check tests ancestry. The publication check above compares the tip at release time.

For both releases, expect `isDraft` to be `false`. In order, `isPrerelease` should be `true` then `false`. Each `selection` array should contain one digest, identical across both releases.

<a name="首次接入检查后怎样复核跨版本删除"></a>

### Check deletions across the first registration

If a promotion spans the introduction of Harness checks, inspect the old version for `.chrono-harness/ci/check.json`. If it is missing and the interval includes deletions, setting `adoption_base` to the old tag cannot recover the deleted files' registrations. Split the evidence at the first registered commit.

1. Retain each push check before adoption and the original report from first registration.
2. Check the interval from first registration to the candidate. For example, `v1.2.0` had no registration. [PR #122](https://github.com/chrono-harness/chrono-harness-main/pull/122) registered a SPEC workflow and five Python files that later moved out. The [first check](https://github.com/chrono-harness/chrono-harness-main/actions/runs/47005300066) used the development baseline at the time.
3. To recheck those deletions, dispatch the registered **Harness check** on a branch containing the candidate. This example starts a workflow with both full commit IDs.

```sh
gh workflow run harness-check.yml --ref dev \
  -f base=1563c9845c08e31608889761e3d785e963211baf \
  -f candidate=91b1a2ddf15bf107e4759a9cc76919ba7bab23e9 \
  -f initial=false
```

In the resulting `check.json`, compare `request.base` and `request.candidate` with the requested commits and inspect `response.status`. The [recorded recheck](https://github.com/chrono-harness/chrono-harness-main/actions/runs/48973444119) covers only that interval. For later pushes with two registered endpoints, use the actual before and after commits.

<a name="更新组织路线图"></a>

## Update the roadmap

Reuse the owners' issues linked from the [pinned roadmap](https://github.com/chrono-harness/chrono-harness-main/issues/15) where possible. GitHub displays whether each child issue is open or closed. When a capability passes acceptance, earlier evidence becomes invalid or priorities change, update the roadmap in the same delivery. Include the capability ID, scope actually checked, date and original result from the owner. Verify current behavior and acceptance against the [product SPEC](../spec/graph.md) and the delivered version against the product's release record.
