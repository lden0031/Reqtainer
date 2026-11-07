#!/usr/bin/env bash
set -u
set -o pipefail

command="${1:-}"
repo_dir="${2:-}"
# In case we need to force overwriting.
force="0"

# Get the absolute path of where the script is. Needed to run the Python scripts.
REQTAINER_HOME="$(cd "$(dirname "$0")" && pwd)"

# Helper functions relevant to this script.
extract_readme_packages() {
    # Takes in a repo directory and extracts linux packages from the README located at the root.
    if [ -d "$1" ]; then
        local readme="${1}/README.md"

        if [ -f "$readme" ]; then
            # sed is used first to extract lines within code blocks (```).
            # Then, another sed is used to join multi-line commands (\).
            # Then, grep to extract lines with apt install or apt-get install.
            # sed is used again to remove everything (e.g. sudo apt install) before a package's name and after (e.g. a comment).
            # Result is then flattened into a single string, and one space is left between each word.
            local raw=$(sed -n '/^```/,/^```/p' "$readme" |
                sed ':a; /\\[[:space:]]*$/ { N; s/\\[[:space:]]*\n/ /; ba; }' |
                grep -E 'apt(-get)?[[:space:]]+install' |
                sed -E 's/.*apt(-get)?[[:space:]]+install//; s/(&&|\|\||;|\||>|#).*//' |
                tr '\n' ' ' |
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
            done

            if [ ${#packages[@]} -gt 0 ]; then
                # Remove duplicate packages and output the result. awk is used to preserve the original order.
                # xargs will strip all leading/trailing whitespace.
                local result_packages=$(printf '%s\n' "${packages[@]}" | awk '!seen[$0]++' | xargs)
                echo "$result_packages"
            else
                # No packages found.
                echo ""
            fi

        else
            # Assumes that no packages are needed.
            echo "README.md missing from input directory" >& 2
            echo ""
        fi

    else
        echo "extract_readme_packages requires an input directory" >& 2
        exit 2
    fi
}

extract_python_run() {
    # Takes in a repo directory and extracts the Python run command from the README located at the root.
    # This is used for creating the Dockerfile.
    if [ -d "$1" ]; then
        local readme="${1}/README.md"

        if [ -f "$readme" ]; then
            # Once again, extract lines within code blocks. We'll filter lines containing "python", "python3" or "python3.x" with -m.
            # Then we'll exclude those lines which mention pip install, pytest, or venv, since those are irrelevant.
            local raw=$(sed -n '/^```/,/^```/p' "$readme" |
                grep -E 'python(3(\.[0-9]+)?)?[[:space:]]+-m' |
                sed -E 's/.*python(3(\.[0-9]+)?)?[[:space:]]+-m[[:space:]]+//g' |
                grep -Ev '^(pip|pytest|venv)([[:space:]]|$)' |
                tr -s ' ')

            # If there's more than 1 line, we can't be sure which one to use. In those cases, we return nothing.
            # Note that $raw doesn't have a trailing newline.
            case "$raw" in
                "")
                    # Empty, so we couldn't find the command.
                    echo "Python run command not found." >& 2
                    echo ""
                    ;;
                *$'\n'*)
                    # There's a newline inside, implying there's 2 or more lines of commands.
                    echo "Python run command is ambiguous." >& 2
                    echo ""
                    ;;
                *)
                    # There's only one line, which is valid.
                    echo "Python run command found." >& 2
                    echo "$raw"
                    ;;
            esac

        else
            # Absence of README will lead to incomplete Dockerfile.
            echo "README.md missing from input directory" >& 2
            echo ""
        fi

    else
        echo "extract_python_run requires an input directory" >& 2
        exit 2
    fi

}

extract_python_ver() {
    # Takes in a repo directory and extracts the Python version from the README located at the root.
    # This is also used for creating the Dockerfile.
    if [ -d "$1" ]; then
        local readme="${1}/README.md"

        if [ -f "$readme" ]; then
            # We'll find the first mention of a Python (3.x) version in the README.
            # This will be assumed to be the version.
            local python_ver=$(grep -iE "python[[:space:]]*([>=:][[:space:]]*)?3\.[0-9]+" "$readme" |
                grep -oE '3\.[0-9]+' |
                head -n 1)

            # A missing Python version will mean it'll be defaulted to 3.12 (as per the proposal).
            if [ -n "$python_ver" ]; then
                echo "README Python version: $python_ver" >& 2
                echo "$python_ver"
            else
                echo "Python version cannot be found from README.md. Defaulting to 3.12" >& 2
                echo "3.12"
            fi

        else
            # Absence of README will lead to default 3.12.
            echo "README.md missing from input directory." >& 2
            echo "3.12"
        fi

    else
        echo "extract_python_ver requires an input directory" >& 2
        exit 2
    fi

}

report_python_ver() {
    # Altered version of extract_python_ver, used as part of generating the report.
    if [ -d "$1" ]; then
        local readme="${1}/README.md"

        if [ -f "$readme" ]; then
            # We'll find the first mention of a Python (3.x) version in the README.
            # This will be assumed to be the version.
            local python_ver=$(grep -iE "python[[:space:]]*([>=:][[:space:]]*)?3\.[0-9]+" "$readme" |
                grep -oE '3\.[0-9]+' |
                head -n 1)

            if [ -n "$python_ver" ]; then
                echo "Python version: $python_ver"
            else
                echo "Python version: unknown"
                echo "      * Could not be found from README.md"
                echo "      * A generated Dockerfile will assume and default to Python 3.12"
            fi

        else
            echo "Python version: unknown"
            echo "      * README.md is missing"
            echo "      * A generated Dockerfile will assume and default to Python 3.12"
        fi

    else
        echo "report_python_ver requires an input directory" >& 2
        exit 2
    fi

}

generate_requirements() {
    # Wrapper function for generating requirements.txt on the root of the input repo directory.
    # Logic for this is entirely handled by the Python side of our tool.
    if [ -d "$1" ]; then
        echo "Attempting to generate requirements.txt..." >& 2
        if [ "$force" = "1" ]; then
            # Bypass the overwrite prompt.
            PYTHONPATH="$REQTAINER_HOME" python3 -m reqtainer requirements "$1" --out "$repo_dir/requirements.txt" --format text --force
        else
            PYTHONPATH="$REQTAINER_HOME" python3 -m reqtainer requirements "$1" --out "$repo_dir/requirements.txt" --format text
        fi

    else
        echo "generate_requirements requires an input directory" >& 2
        exit 2
    fi

}

generate_dockerfile() {
    # Generates a Dockerfile on the root of the input repo directory.
    # Linux packages and run command are extracted from the README.
    # Structure of Dockerfile uses our Assignment 2 as reference.
    if [ -d "$1" ]; then
        # Before we continue, we need to check for an existing Dockerfile.
        # And if not forced, user will be prompted for overwriting first.
        local docker_path="$1/Dockerfile"
        if [ -f "$docker_path" ] && [ "$force" != "1" ]; then
            # If this is is being run on a non-interactive terminal (e.g. scripts, tests),
            # we won't be waiting for input.
            if [ ! -t 0 ]; then
                echo "Error: $docker_path already exists. Use --force to overwrite." >& 2
                exit 2
            fi

            local response
            read -r -p "Existing Dockerfile found. Overwrite? (y/n): " response
            if [[ "$response" != "y" && "$response" != "Y" ]]; then
                echo "Overwriting denied, Dockerfile creation aborted." >& 2
                return 2
            fi
        fi

        local linux_packages=$(extract_readme_packages "$1")
        local python_run=$(extract_python_run "$1")
        local python_ver=$(extract_python_ver "$1")

        echo "Generating Dockerfile at root of $1" >& 2

        {
        # Start off with the header, with the Python version found (default 3.12).
            echo "FROM python:$python_ver-slim"
            echo ""

        # If there's any packages, we'll include the RUN line with said packages.
        # cat << EOF basically just takes whatever we write until EOF.
        # Indentation must be removed for this.
            if [ -n "$linux_packages" ]; then
                cat << EOF
RUN apt-get update && apt-get install -y --no-install-recommends \\
    $linux_packages \\
    && apt-get clean \\
    && rm -rf /var/lib/apt/lists/*

EOF
            fi

            # Another section to add to the Dockerfile. This is essentially just boilerplate.
            cat << EOF
WORKDIR /app

COPY requirements.txt .

RUN python -m pip install -r requirements.txt

COPY . .

EOF

            # Note if the run command is not found, we will be unable to place it here.
            # In that case we'll leave a comment for clarification.
            if [ -n "$python_run" ]; then
                # python_run may contain multiple words, which we'll have to put into this list.
                local cmd="[\"python\", \"-m\""
                for w in $python_run; do
                    cmd+=", \"$w\""
                done
                echo "CMD $cmd]"
            else
                echo "# Unable to resolve run command. Manual input is required."
                echo "# CMD [\"python\", \"-m\", <REPLACE HERE>]"
            fi
        
        } > "$docker_path" || {
            # In case writing somehow fails (e.g. no writing permissions).
            echo "Could not write to $docker_path" >& 2
            return 2
        }
        echo "Dockerfile generated." >& 2

    else
        echo "generate_dockerfile requires an input directory" >& 2
        exit 2
    fi

}

compare_python_imports() {
    # Lists external imports from the repo's Python scripts, and also does a comparison against the README, if it exists.
    # Logic for this is entirely handled by the Python side of our tool.
    if [ -d "$1" ]; then
        echo "Listing and comparing imports..." >& 2
        PYTHONPATH="$REQTAINER_HOME" python3 -m reqtainer check "$1" --format text

    else
        echo "compare_python_imports requires an input directory" >& 2
        exit 2
    fi
}

list_readme_packages() {
    # Lists Linux packages found from README, separated by comma and space, if there's any.
    # Also includes a count.
    if [ -d "$1" ]; then
        local readme="${1}/README.md"

        if [ -f "$readme" ]; then
            echo "Listing system packages from README..." >& 2
            local packages=$(extract_readme_packages "$1")
            local pkg_count=$(echo "$packages" | wc -w)

            if [ "$pkg_count" -gt 0 ]; then
                echo "Found: $(echo "$packages" | sed 's/ /, /g') ($pkg_count found)"
            else
                echo "No packages found."
            fi

        else
            echo "Warning: README.md missing from repo root. System packages and Python version cannot be identified."
        fi

    else
        echo "list_readme_packages requires an input directory" >& 2
        exit 2
    fi
}



# The main part of the script, which handles the main flow and commands.
if [ "$#" -eq 0 ]; then
    # Argument(s) missing.
    echo "Missing command. Run './reqtainer.sh --help' to see available commands" >& 2
    exit 2

elif [ -z "$command" ] || [ -e "$command" ]; then
    # Empty command or file path, which is disallowed.
    echo "Command must be a non-empty string and not a file path. Run './reqtainer.sh --help' to see available commands" >& 2
    exit 2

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
            echo "  --help | -h"
            echo "      Displays this help message."
            echo "  --report <repo>"
            echo "      Reports found Python dependencies and Linux packages in <repo>."
            echo "  --generate-reqs <repo> [--force | -f]"
            echo "      Generates a requirements.txt, placing it in <repo>."
            echo "      Python package dependencies are identified from <repo>."
            echo "      Prompt for overwriting required if requirements.txt already exists, unless forced."
            echo "  --generate-docker <repo> [--force | -f]"
            echo "      Generates a Dockerfile, placing it in <repo>."
            echo "      Includes instructions for installing Linux packages, extracted from a README in the root of <repo>."
            echo "      Prompt for overwriting required if Dockerfile already exists, unless forced."
            ;;

        --report)
            if [ -d "$repo_dir" ]; then
                # Generate a simple human-readable report for the identified Linux and Python packages.
                # This will also make a comparison with the existing requirements.txt. Note that this does not make a Dockerfile comparison.
                echo "------- README REQUIREMENTS -------"
                list_readme_packages "$repo_dir"
                echo ""
                report_python_ver "$repo_dir"
                echo ""
                echo "------- PYTHON PACKAGES -------"
                compare_python_imports "$repo_dir"
            else
                echo "Missing repo directory. Try again with './reqtainer.sh --report <repo>'" >& 2
                exit 2
            fi
            ;;

        --generate-reqs)
            if [ -d "$repo_dir" ]; then
                # The logic for generating requirements.txt will be entirely handled by the Python side.
                # This command allows forcing so we should check for that.
                if [ "${3:-}" = "--force" ] || [ "${3:-}" = "-f" ]; then
                    force="1"
                fi

                generate_requirements "$repo_dir"
            else
                echo "Missing repo directory. Try again with './reqtainer.sh --generate-reqs <repo>'" >& 2
                exit 2
            fi
            ;;

        --generate-docker)
            if [ -d "$repo_dir" ]; then
                # Forcing is allowed.
                if [ "${3:-}" = "--force" ] || [ "${3:-}" = "-f" ]; then
                    force="1"
                fi

                generate_dockerfile "$repo_dir"
            else
                echo "Missing repo directory. Try again with './reqtainer.sh --generate-docker <repo>'" >& 2
                exit 2
            fi
            ;;
        
        *)
            echo "Unknown command. Run './reqtainer.sh --help' to see recognized commands" >& 2
            exit 2
            ;;

    esac

fi