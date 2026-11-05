#!/usr/bin/env bash
set -u
set -o pipefail

command="${1:-}"

# Helper functions relevant to this script.
extract_readme_packages() {
    # Takes in a repo directory and extracts linux packages from the README located at the root.
    if [ -d "$1" ]; then
        local readme="${1}/README.md"

        if [ -f "$readme" ]; then
            # sed is used first to extract lines within code blocks (```).
            # Then, grep to extract lines with apt install or apt-get install.
            # sed is used again to remove everything (e.g. sudo apt install) before a package's name.
            # Then, blackslashes and newlines are removed to flatten the result into a single string, and one space is left between each word.
            local raw=$(sed -n '/^```/,/^```/p' "$readme" |
                grep -E 'apt(-get)?[[:space:]]+install' |
                sed -E 's/.*apt(-get)?[[:space:]]+install[[:space:]]+//g' |
                tr -d '\\\r\n' |
                tr -s ' ')

            # We'll store a list of packages here.
            local packages=()
            # Sometimes what we extracted may also contain flags (e.g. -y), so we'll need to filter those.
            # We'll look through each word (separated by space) from what we extracted earlier.
            for p in $raw; do
                if [[ "$p" =~ ^- ]]; then
                    continue
                fi
                packages+=("$p")

            if [ ${#packages[@]} -gt 0]; then
                # Remove duplicate packages and output the result.
                local result_packages=$(echo -n "${packages[@]}" | tr ' ' '\n' | sort -u | tr '\n' ' ')
                echo -n "$result_packages"
            else
                # No packages found.
                echo -n ""
            fi

        else
            # Assumes that no packages are needed.
            echo "README.md missing from input directory" >& 2
            echo -n ""

    else
        echo "extract_readme_packages requires an input directory" >& 2
        exit 1
    fi
}

extract_python_run() {
    # Takes in a repo directory and extracts the Python run command from the README located at the root.
    # This is used for creating the Dockerfile.
    if [ -d "$1" ]; then
        local readme="${1}/README.md"

        if [ -f "$readme" ]; then
            # Once again, extract lines within code blocks. We'll filter lines containing "python", "python3" or "python3.x" with -m.
            # Then we'll exclude those lines which mention pip install or pytest, since those are irrelevant.
            local raw=$(sed -n '/^```/,/^```/p' "$readme" |
                grep -E 'python(3(\.[0-9]+)?)?[[:space:]]+-m' |
                grep -Ev 'pip install|pytest' |
                sed -E 's/.*python(3(\.[0-9]+)?)?[[:space:]]+-m[[:space:]]+//g' |
                tr -d '\\\r\n' |
                tr -s ' ')

            # Ideally we'd get 1 word from raw. If there's none, we couldn't find it.
            # If there's more than 1, we can't be sure which one to use.
            local raw_length=$(wc -w <<< "$raw")
            case "$raw_length" in
                1)
                    echo "Run command found" >& 2
                    echo "$raw"
                    ;;
                0)
                    echo "Run command not found" >& 2
                    echo -n ""
                    ;;
                *)
                    echo "Run command is ambiguous" >& 2
                    echo -n ""
                    ;;
            esac

        else
            # Absence of README will lead to incomplete Dockerfile.
            echo "README.md missing from input directory" >& 2
            echo -n ""

    else
        echo "extract_readme_packages requires an input directory" >& 2
        exit 1
    fi

}



# The main part of the script, which handles commands.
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
            echo "      Includes instructions for installing Linux packages, extracted from a README in the root of <repo>."
            ;;
        
        *)
            echo "Unknown command. Run './reqtainer.sh --help' to see recognized commands" >& 2
            exit 1
            ;;


    esac

fi