#!/bin/sh
set -eu

# Refuse to start a download if the host didn't bind this operation to its allocation.
if [ -z "${CHRONO_ARTIFACT_DIRECTORY-}" ] || [ "${TMPDIR-}" != "$CHRONO_ARTIFACT_DIRECTORY" ]; then
    printf '%s\n' 'Use the registered trace.acceptance operation.' >&2
    exit 2
fi

invalid_request() {
    printf '%s\n' 'Supply the repository, positive run ID and attempt.' >&2
    exit 2
}

# Only interpolate these JSON-safe characters. The CI reader validates the full request.
case ${CHRONO_TRACE_REPOSITORY-} in
    *[!a-zA-Z0-9_./-]*|*/*/*|/*|*/) invalid_request ;;
    */*) ;;
    *) invalid_request ;;
esac
for number in "${CHRONO_TRACE_RUN-}" "${CHRONO_TRACE_ATTEMPT-}"; do
    case $number in ''|0*|*[!0-9]*) invalid_request ;; esac
done
printf '{"repository":"%s","run_id":%s,"attempt":%s,"verify_originals":true}\n' \
    "$CHRONO_TRACE_REPOSITORY" "$CHRONO_TRACE_RUN" "$CHRONO_TRACE_ATTEMPT" |
    command .chrono-harness/bin/chrono-ci trace-run-v1
