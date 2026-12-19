# Look up releases for a SPEC requirement

[中文](versions.zh-CN.md) · [SPEC catalog and dependency graph](graph.md)

<a name="查询规格的发行版本"></a>

Run these commands from the entry repository after installing its tools. `chrono-spec` reads the pinned catalog and uses the GitHub CLI with your existing account to look up public releases, tags and Git objects.

| Question | Command | What to check |
| --- | --- | --- |
| What changed in chrono-pr v0.1.22? | `mise exec -- chrono-spec release pr v0.1.22` | Check the recorded changes, the commit the tag resolves to and the evidence links. |
| Which releases changed `pr/run-watch`? | `mise exec -- chrono-spec versions pr/run-watch` | Read planned changes separately from published additions, revisions, fixes and removals. |

Each tag marks a change. To determine whether the behavior still applies, check subsequent revisions and removals, then verify which version the consumer actually uses.

The tool repository maintains the [version query contract](https://github.com/chrono-harness/chrono-harness-spec/blob/dev/docs/versions.md) for delivery records, tags and historical releases. See the [v0.1.8 contract](https://github.com/chrono-harness/chrono-harness-spec/blob/v0.1.8/docs/versions.md) for that release of the tool.
