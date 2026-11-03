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
        --help | -h)
            # All additional arguments are ignored.
            echo "ReqTainer is an offline tool with three core features:"
            echo "  -Python dependency analysis"
            echo "  -Linux dependency extraction (from README)"
            echo "  -Generation of requirements.txt/Dockerfile"
            echo ""
            echo "Commands:"
            echo "  --help / -h"
            echo "      Displays this help message."
            echo "  --report <repo>"
            echo "      Reports found Python dependencies and Linux packages in <repo>."
            echo "  --generate-reqs <repo>"
            echo "      Generates a requirements.txt, placing it in <repo>."
            echo "      Python package dependencies are identified from <repo>."
            echo "  --generate-docker <repo>"
            echo "      Generates a Dockerfile, placing it in <repo>."
            echo "      Includes installing Linux packages, extracted from a README in the root of <repo>."
            ;;
        
        *)
            echo "Unknown command. Run './reqtainer.sh --help' to see recognized commands" >& 2
            exit 1
            ;;


    esac

fi