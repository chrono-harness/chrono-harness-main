#!/bin/sh
# Finish the atomic installation before reporting a signal to the caller.
trap 'exit 1' HUP INT TERM
(
    trap '' HUP INT TERM
    exec .chrono-harness/bin/chrono-harness retention --host-root . --install-default .chrono-harness/default-retention.json
)
