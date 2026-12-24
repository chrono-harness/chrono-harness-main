//! Deployment checks for the files selected by this host.
#![allow(unexpected_cfgs)]
#[cfg(verus_keep_ghost)]
use vstd::prelude::*;

/// Initialize retention before scheduling the first maintenance round.
#[cfg_attr(verus_keep_ghost, verus_spec(accepted =>
    ensures accepted == (commands.len() == (if instructions { 4usize } else { 3usize })
        && commands@[0]@ == "sh .chrono-harness/install-tools.sh"@
        && (!instructions || commands@[1]@ == "mise exec -- chrono-instructions sync-rules --host-root ."@)
        && commands@[commands@.len() - 2]@ == "sh .chrono-harness/setup-check-retention.sh"@
        && commands@[commands@.len() - 1]@ == "sh .chrono-harness/setup-maintenance.sh"@)
))]
pub fn setup_sequence(commands: &[String], instructions: bool) -> bool {
    if commands.len() != (if instructions { 4usize } else { 3usize }) {
        return false;
    }
    commands[0] == "sh .chrono-harness/install-tools.sh".to_string()
        && (!instructions
            || commands[1]
                == "mise exec -- chrono-instructions sync-rules --host-root .".to_string())
        && commands[commands.len() - 2] == "sh .chrono-harness/setup-check-retention.sh".to_string()
        && commands[commands.len() - 1] == "sh .chrono-harness/setup-maintenance.sh".to_string()
}

pub const DEPLOYED_MAINTENANCE: &'static str = include_str!("../setup-maintenance.sh");

// The native deployment test checks the script bytes. The sh tests exercise the
// command boundary, including the distinction between a missing report and an I/O error.
pub const DEPLOYED_TRACE: &'static str = include_str!("../trace-acceptance.sh");

#[cfg_attr(verus_keep_ghost, verus_spec(accepted =>
    ensures accepted == (digest@ == "d1aa19a67c8def854c09f975b24d99fea024c71917ea9ec3e966e1e82b5714c0"@)
))]
pub fn trace_digest_matches(digest: &String) -> bool {
    *digest == "d1aa19a67c8def854c09f975b24d99fea024c71917ea9ec3e966e1e82b5714c0".to_string()
}

#[cfg_attr(verus_keep_ghost, verus_spec(accepted =>
    ensures accepted == (digest@ == "7ac972efe6ec5f47e65f3d3b3310c47d767765041df587d5574f67505bd1edbc"@)
))]
pub fn maintenance_digest_matches(digest: &String) -> bool {
    *digest == "7ac972efe6ec5f47e65f3d3b3310c47d767765041df587d5574f67505bd1edbc".to_string()
}

pub const MISE_MANIFEST: &'static str =
    include_str!("../../.config/mise/conf.d/chrono-harness.toml");

/// The host check dispatches to the installed SPEC tool with the catalog check command.
#[cfg_attr(verus_keep_ghost, verus_spec(recipe =>
    ensures recipe@ == r#"[tasks.spec-check]
description = "Validate the entry repository catalog and pinned product index"
run = "chrono-spec check"
"#@
))]
pub fn deployed_spec_check() -> &'static str {
    include_str!("../../.config/mise/conf.d/spec.toml")
}

/// The template renders these same rows into both mise platform tables.
#[cfg_attr(verus_keep_ghost, verus_spec(fields =>
    ensures linux ==> fields.0@ == "linux-x86_64"@ && fields.1 == 1,
        !linux ==> fields.0@ == "macos-aarch64"@ && fields.1 == 2
))]
pub fn installed_asset(linux: bool) -> (&'static str, usize) {
    if linux {
        ("linux-x86_64", 1)
    } else {
        ("macos-aarch64", 2)
    }
}

/// mise reports file/key presence and applies the selected Rust-regex expression.
#[derive(Clone, Copy)]
pub enum InstalledValue {
    Pin,
    Use,
    Reject,
}

#[cfg_attr(verus_keep_ghost, verus_spec(action =>
    ensures !present ==> action == InstalledValue::Pin,
        present && matches ==> action == InstalledValue::Use,
        present && !matches ==> action == InstalledValue::Reject
))]
pub fn installed_value(present: bool, matches: bool) -> InstalledValue {
    if !present {
        InstalledValue::Pin
    } else if matches {
        InstalledValue::Use
    } else {
        InstalledValue::Reject
    }
}

#[cfg_attr(verus_keep_ghost, verus_spec(pattern =>
    ensures is_version ==> pattern@ == "^[0-9]+[.][0-9]+[.][0-9]+(-[A-Za-z0-9-]+([.][A-Za-z0-9-]+)*)?$"@,
        !is_version ==> pattern@ == "^sha256:[a-f0-9]{64}$"@
))]
pub fn installed_pattern(is_version: bool) -> &'static str {
    if is_version {
        "^[0-9]+[.][0-9]+[.][0-9]+(-[A-Za-z0-9-]+([.][A-Za-z0-9-]+)*)?$"
    } else {
        "^sha256:[a-f0-9]{64}$"
    }
}

pub const INSTALLED_CONFIG: &'static str =
    include_str!("../../.config/mise/conf.d/selected-chrono-harness.toml");

pub const REGISTERED_CI_WORKFLOW: &'static str =
    include_str!("../../.github/workflows/harness-check.yml");

pub const INSTALLED_AUTO_MERGE_WORKFLOW: &'static str =
    include_str!("../../.github/workflows/dependabot-auto-merge.yml");

pub const DEPLOYED_CI_BOOTSTRAP: (&'static str, &'static str) = (
    include_str!("bootstrap.sh"),
    include_str!("launch-hosted.sh"),
);

pub const DEPLOYED_INSTALLATION_CHECK: &'static str = include_str!("../check-installation.sh");

pub const DEPLOYED_TOOL_INSTALLER: &'static str = include_str!("../install-tools.sh");

#[cfg_attr(verus_keep_ghost, verus_spec(entry =>
    ensures entry@ == r#"#!/bin/sh
# Finish the atomic installation before reporting a signal to the caller.
trap 'exit 1' HUP INT TERM
(
    trap '' HUP INT TERM
    exec .chrono-harness/bin/chrono-harness retention --host-root . --install-default .chrono-harness/default-retention.json
)
"#@
))]
pub fn deployed_retention_setup() -> &'static str {
    include_str!("../setup-check-retention.sh")
}

#[cfg_attr(verus_keep_ghost, verus_spec(accepted =>
    ensures accepted == (digest@ == "d89d2fa564d212f9ec894b9c23e9682104de04dc54f1e3e6f1ed91608d8a1c0c"@)
))]
pub fn installer_digest_matches(digest: &String) -> bool {
    *digest == "d89d2fa564d212f9ec894b9c23e9682104de04dc54f1e3e6f1ed91608d8a1c0c".to_string()
}

/// Both deployed files are inputs to this proof compilation and its native test.
pub const DEPLOYED_ROADMAP: (&'static str, &'static str) = (
    include_str!("../../.github/roadmap.cjs"),
    include_str!("../../.github/workflows/issue-roadmap.yml"),
);

/// The native caller hashes the actual UTF-8 bytes embedded above.
#[cfg_attr(verus_keep_ghost, verus_spec(accepted =>
    ensures accepted == (script@ == "f598cdf74c8d74c2b9cedd95d0a9c462f41bbee180f042634c399b72cd64c527"@ && workflow@ == "c97539603cf174d7e7dfcfa53eb36e6b6a593252e5630daf66b7c6f164eea404"@)
))]
pub fn roadmap_matches(script: &String, workflow: &String) -> bool {
    *script == "f598cdf74c8d74c2b9cedd95d0a9c462f41bbee180f042634c399b72cd64c527".to_string()
        && *workflow
            == "c97539603cf174d7e7dfcfa53eb36e6b6a593252e5630daf66b7c6f164eea404".to_string()
}
