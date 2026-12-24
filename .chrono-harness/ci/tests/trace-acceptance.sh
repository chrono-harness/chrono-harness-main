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
            raw_json) printf '%s' "$reply" ;;
            resolved|missing_report|transport) printf '%s\n' "$reply" ;;
            cli_error) printf '%s\n' 'invalid trace request' >&2; exit 17 ;;
            *) exit 95 ;;
        esac
    }
    . ./.chrono-harness/trace-acceptance.sh
)

check_trace() (
    reply=$3
    # A marker preserves even a final blank line in command substitution.
    expected="$reply
exit=$2"
    if [ "$1" = raw_json ]; then expected="${reply}exit=$2"; fi
    actual=$(
        status=0
        if [ "$2" = 0 ]; then
            exercise_trace "$1" 2>/dev/null || status=$?
        else
            exercise_trace "$1" 2>&1 >/dev/null || status=$?
        fi
        printf 'exit=%s' "$status"
    )
    if [ "$actual" != "$expected" ]; then
        printf '%s expected %s "%s", got "%s"\n' "$1" "$2" "$reply" "$actual" >&2
        exit 1
    fi
    # Also catch extra output accidentally forwarded to the other stream.
    combined=$(
        status=0
        exercise_trace "$1" 2>&1 || status=$?
        printf 'exit=%s' "$status"
    )
    [ "$combined" = "$expected" ] || exit 1
)
check_trace raw_json 0 '{"schema":"chrono-ci-trace/v1","status":"resolved","diagnostics":[]}'
check_trace resolved 0 '{"schema":"chrono-ci-trace/v1","status":"resolved","units":[{"report_bytes_equal":true}],"diagnostics":[],"judgment":{"status":"warn"}}'
check_trace missing_report 0 '{"schema":"chrono-ci-trace/v1","status":"missing","units":[{"original_gap":{"kind":"missing"}}],"diagnostics":[{"kind":"missing"}]}'
check_trace transport 0 '{"schema":"chrono-ci-trace/v1","status":"transport","units":[{"original_gap":{"kind":"transport"}}],"diagnostics":[{"kind":"transport"}]}'
check_trace cli_error 17 'invalid trace request'
for scenario in unmanaged mismatch empty; do
    check_trace "$scenario" 2 'Use the registered trace.acceptance operation.'
done
for scenario in missing invalid attempt leading repo; do
    check_trace "$scenario" 2 'Supply the repository, positive run ID and attempt.'
done
