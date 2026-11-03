#!/usr/bin/env bash
set -u
set -o pipefail

command="${1:-}"

if [ "$#" -eq 0 ]; then
    # Argument(s) missing.
    echo "Missing command.. Run './reqtainer.sh --help' to see available commands" >& 2
    exit 1

elif [ -z "$command" ] || [ -e "$command" ]; then
    # Empty command or file path, which is disallowed.
    echo "Command must be a non-empty string and not a file path. Run './reqtainer.sh --help' to see available commands" >& 2
    exit 1

else
    # Case statement used to handle each of the commands in this script.
    case "$command" in
        --help)
            # All additional arguments are ignored.
            echo "PLACEHOLDER. DISPLAY HELP MESSAGE(S) HERE."
            ;;

    esac

fi