#!/bin/sh
set -eu

# Source the installer in a subshell. Neither dependency can reach the host.
exercise() (
    unset CI GITHUB_ACTIONS CHRONO_WORKTREE_SCOPE CHRONO_WORKTREE_TIMER
    scenario=$1
    case $scenario in
        ci) CI=true ;;
        actions) GITHUB_ACTIONS=true ;;
        off) CHRONO_WORKTREE_TIMER=off ;;
        default) ;;
        *) CHRONO_WORKTREE_SCOPE='/private/task scope/*.json' ;;
    esac
    check_inputs() {
        [ "$#" = 4 ] &&
            [ "$1" = .chrono-harness/config.json ] &&
            [ "$2" = .chrono-harness/worktree.json ] &&
            [ "$3" = .chrono-harness/cleanup.json ] &&
            [ "$4" = .chrono-harness/maintenance-worker.toml ] || exit 89
    }
    git() {
        case $scenario in ci|actions|off) exit 88 ;; esac
        case "$*" in
            'rev-parse --show-toplevel')
                case $scenario in
                    top-error) return 18 ;;
                    subdir) printf '%s\n' /other ;;
                    *) pwd -P ;;
                esac ;;
            'rev-parse --absolute-git-dir')
                case $scenario in
                    subdir) exit 87 ;;
                    metadata-error) return 19 ;;
                    empty-dirs) return 0 ;;
                    *) printf '%s\n' /owner/.git ;;
                esac ;;
            'rev-parse --path-format=absolute --git-common-dir')
                case $scenario in
                    common-error) return 20 ;;
                    empty-dirs) return 0 ;;
                    linked) printf '%s\n' /other/.git ;;
                    *) printf '%s\n' /owner/.git ;;
                esac ;;
            'ls-files --error-unmatch -- '*)
                shift 3
                check_inputs "$@"
                case $scenario in
                    linked|empty-dirs) exit 86 ;;
                    untracked) return 1 ;;
                    index-error) return 21 ;;
                esac ;;
            'diff --quiet HEAD -- '*)
                shift 4
                check_inputs "$@"
                case $scenario in
                    untracked|index-error) exit 85 ;;
                    dirty) return 1 ;;
                    diff-error) printf '%s\n' 'diff failed' >&2; return 22 ;;
                esac ;;
            *) exit 90 ;;
        esac
    }
    mise() {
        [ "$1 $2 $3 $4 $5 $6" = 'exec -- chrono-worktree host-maintenance-install --host-root .' ] || exit 91
        shift 6
        [ "$1 $2 $3 $4" = '--label-prefix chrono.worktree --worker-pin .chrono-harness/maintenance-worker.toml' ] || exit 92
        shift 4
        if [ "$scenario" = default ]; then
            [ "$#" = 0 ] || exit 93
        else
            [ "$#" = 2 ] && [ "$1" = --scope ] && [ "$2" = "$CHRONO_WORKTREE_SCOPE" ] || exit 94
        fi
        printf '%s\n' called
        if [ "$scenario" = refused ]; then return 17; fi
    }
    . ./.chrono-harness/setup-maintenance.sh
)

check_setup() {
    status=0
    # Keep diagnostics separate from the installer's stdout without temporary files.
    actual=$(
        exec 3>&1
        output=$(exercise "$1" 2>&3) || status=$?
        printf 'stdout=%s' "$output"
        exit "$status"
    ) || status=$?
    expected="${4:+$4
}stdout=$3"
    if [ "$status" != "$2" ] || [ "$actual" != "$expected" ]; then
        printf '%s expected exit %s and "%s", got %s and "%s"\n' "$1" "$2" "$expected" "$status" "$actual" >&2
        exit 1
    fi
}
check_setup default 0 called
check_setup ci 0 ''
check_setup off 0 ''
check_setup linked 0 ''
check_setup scoped 0 called
check_setup refused 17 called
check_setup actions 0 ''
check_setup subdir 0 ''
check_setup top-error 18 ''
check_setup metadata-error 19 ''
check_setup common-error 20 ''
check_setup empty-dirs 0 ''
notice='Commit the maintenance inputs and rerun setup.'
check_setup untracked 0 '' "$notice"
check_setup dirty 0 '' "$notice"
check_setup index-error 21 ''
check_setup diff-error 22 '' 'diff failed'
