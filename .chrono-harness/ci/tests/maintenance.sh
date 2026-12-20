#!/bin/sh
set -eu

# Source the installer in a subshell. Neither dependency can reach the host.
exercise() (
    unset CI GITHUB_ACTIONS CHRONO_WORKTREE_SCOPE CHRONO_WORKTREE_TIMER
    scenario=$1
    case $scenario in
        ci) CI=true ;;
        off) CHRONO_WORKTREE_TIMER=off ;;
        default) ;;
        *) CHRONO_WORKTREE_SCOPE='/private/task scope/*.json' ;;
    esac
    git() {
        case "$*" in
            'rev-parse --show-toplevel') pwd -P ;;
            'rev-parse --absolute-git-dir') printf '%s\n' /owner/.git ;;
            'rev-parse --path-format=absolute --git-common-dir')
                if [ "$scenario" = linked ]; then
                    printf '%s\n' /other/.git
                else
                    printf '%s\n' /owner/.git
                fi ;;
            'ls-files --error-unmatch -- '*|'diff --quiet HEAD -- '*) ;;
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
    actual=$(exercise "$1") || status=$?
    if [ "$status" != "$2" ] || [ "$actual" != "$3" ]; then
        printf '%s expected exit %s and "%s", got %s and "%s"\n' "$1" "$2" "$3" "$status" "$actual" >&2
        exit 1
    fi
}
check_setup default 0 called
check_setup ci 0 ''
check_setup off 0 ''
check_setup linked 0 ''
check_setup scoped 0 called
check_setup refused 17 called
