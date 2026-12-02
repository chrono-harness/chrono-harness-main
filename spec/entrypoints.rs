//! Verify the deployed Product SPEC workflow and mise recipe at compile time.
//! GitHub Actions and mise supply the interpretation of these fixed recipes.
use vstd::prelude::*;

verus! {
/// The deployed mise task discovers the Python tests before checking the catalog.
pub fn deployed_mise_recipe() -> (source: &'static str)
    ensures source@ == r#"[tasks.spec-check]
description = "Verify the versioned SPEC catalogs, dependency graph and release queries"
run = ["python3 -B -m unittest discover -s spec", "python3 -B spec/query.py check"]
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
    paths: ['spec/**', '.config/mise/conf.d/spec.toml', '.github/workflows/spec.yml']
  push:
    branches: [dev, main]
    paths: ['spec/**', '.config/mise/conf.d/spec.toml', '.github/workflows/spec.yml']
permissions:
  contents: read
jobs:
  verify:
    runs-on: ubuntu-24.04
    steps:
      - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1
        with:
          persist-credentials: false
      - uses: jdx/mise-action@3277a0f272901982804abc53abd93520db809be4
        with:
          version: 2026.11.12
          cache: false
          install: false
      - run: mise run spec-check
        env:
          GH_TOKEN: ${{ github.token }}
"#@,
{
    include_str!("../.github/workflows/spec.yml")
}
}
