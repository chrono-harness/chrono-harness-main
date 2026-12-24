#!/bin/sh
set -eu

# Run the deployed adapter in isolation. No GitHub or CI program is executed.
exercise_trace() (
    CHRONO_ARTIFACT_DIRECTORY='/private/runs/with spaces'
    TMPDIR=$CHRONO_ARTIFACT_DIRECTORY
    CHRONO_TRACE_REPOSITORY=org/project-x
    CHRONO_TRACE_RUN=72
    CHRONO_TRACE_ATTEMPT=3
    scenario=$1
    case $scenario in
        unmanaged) unset CHRONO_ARTIFACT_DIRECTORY ;;
        mismatch) TMPDIR=/tmp ;;
        empty) CHRONO_ARTIFACT_DIRECTORY= TMPDIR= ;;
        missing) unset CHRONO_TRACE_RUN ;;
        invalid) CHRONO_TRACE_RUN='12,"job_id":4' ;;
        attempt) CHRONO_TRACE_ATTEMPT=0 ;;
        leading) CHRONO_TRACE_RUN=01 ;;
        repo) CHRONO_TRACE_REPOSITORY='org/repo"bad' ;;
    esac
    command() {
        [ "$#" = 2 ] && [ "$1" = .chrono-harness/bin/chrono-ci ] && [ "$2" = trace-run-v1 ] || exit 90
        [ "$TMPDIR" = '/private/runs/with spaces' ] || exit 91
        IFS= read -r request || exit 92
        [ "$request" = '{"repository":"org/project-x","run_id":72,"attempt":3,"verify_originals":true}' ] || exit 93
        if IFS= read -r line; then exit 94; fi
        case $scenario in
            resolved) printf '%s\n' '{"status":"resolved"}' ;;
            missing_report) printf '%s\n' '{"status":"missing"}' ;;
            transport) printf '%s\n' 'download failed' >&2; exit 17 ;;
            *) exit 95 ;;
        esac
    }
    . ./.chrono-harness/trace-acceptance.sh
)

check_trace() {
    status=0
    actual=$(exercise_trace "$1" 2>&1) || status=$?
    if [ "$status" != "$2" ] || [ "$actual" != "$3" ]; then
        printf '%s expected %s "%s", got %s "%s"\n' "$1" "$2" "$3" "$status" "$actual" >&2
        exit 1
    fi
}
check_trace resolved 0 '{"status":"resolved"}'
check_trace missing_report 0 '{"status":"missing"}'
check_trace transport 17 'download failed'
for scenario in unmanaged mismatch empty; do
    check_trace "$scenario" 2 'Use the registered trace.acceptance operation.'
done
for scenario in missing invalid attempt leading repo; do
    check_trace "$scenario" 2 'Supply the repository, positive run ID and attempt.'
done
