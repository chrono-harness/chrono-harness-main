#!/bin/sh
set -eu
test "$(readlink AGENTS.md)" = CLAUDE.md
chrono-pr pr-reminders
chrono-ci verify --host-root . --config .chrono-harness/ci/github.json
