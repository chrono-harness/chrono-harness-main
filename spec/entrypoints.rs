//! Verify the deployed Product SPEC workflow and mise recipe at compile time.
//! GitHub Actions and mise supply the interpretation of these fixed recipes.
use vstd::prelude::*;

verus! {
/// The deployed mise task discovers the Python tests before checking the catalog.
pub fn deployed_mise_recipe() -> (source: &'static str)
    ensures source@ == r#"[tasks.spec-check]
description = "Verify the versioned SPEC catalogs, dependency graph and release queries"
run = ["python3 -B -m unittest discover -s spec", "python3 -B spec/query.py check"]

[tasks.spec-release-native-check]
description = "Install the verified SPEC classifier and observe ordinary release queries"
run = "python3 -B spec/prepare_release.py"
"#@,
{
    include_str!("../.config/mise/conf.d/spec.toml")
}

/// The deployed workflow calls the same task on SPEC changes with read-only access.
pub fn deployed_github_workflow() -> (source: &'static str)
    ensures source@ == r#"name: Product SPEC
on:
  pull_request:
    branches: [dev, main]
    paths: ['spec/**', '.chrono-harness/projects.json', '.config/mise/conf.d/spec.toml', '.config/mise/conf.d/chrono-harness.toml', '.github/workflows/spec.yml']
  push:
    branches: [dev, main]
    paths: ['spec/**', '.chrono-harness/projects.json', '.config/mise/conf.d/spec.toml', '.config/mise/conf.d/chrono-harness.toml', '.github/workflows/spec.yml']
permissions:
  contents: read
jobs:
  verify:
    runs-on: ubuntu-24.04
    steps:
      - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1
        with:
          fetch-depth: 0
          persist-credentials: false
      - uses: jdx/mise-action@3277a0f272901982804abc53abd93520db809be4
        with:
          version: 2026.11.12
          cache: false
          install: false
      - run: mise install rust http:verus http:chrono-harness
      - run: mise run spec-release-native-check
      - run: mise run spec-check
        env:
          GH_TOKEN: ${{ github.token }}
      - uses: actions/upload-artifact@cf430e030ddbb5b0abf93d22962f4752f3646cd9
        if: ${{ always() }}
        with:
          name: spec-release-native-${{ github.run_id }}-${{ github.run_attempt }}
          path: .chrono-harness/state/spec-release/
          if-no-files-found: ignore
          include-hidden-files: true
          retention-days: 7
"#@,
{
    include_str!("../.github/workflows/spec.yml")
}
}
