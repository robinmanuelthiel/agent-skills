#!/usr/bin/env bash
# Set a repository-level Agents secret without leaking its value.
# `gh` supports Agents secrets (not Agents variables); identifiers can be stored as secrets.
# Usage: printf %s "$VALUE" | set-agents-config.sh OWNER/REPO NAME
# Refuses to overwrite an existing secret unless FORCE=1.
set -euo pipefail

repo=${1:?OWNER/REPO}; name=${2:?NAME}

case "$name" in
  GITHUB_*|[0-9]*) echo "Invalid name: must not start with GITHUB_ or a digit." >&2; exit 64 ;;
esac
[[ "$name" =~ ^[A-Za-z0-9_]+$ ]] || { echo "Invalid name: letters, digits, underscore only." >&2; exit 64; }
[ -t 0 ] && { echo "Pipe the value on stdin; never pass it as an argument." >&2; exit 64; }

if ! existing=$(gh secret list --app agents -R "$repo" --json name -q '.[].name'); then
  echo "Could not list Agents secrets (not treated as absent)." >&2; exit 1
fi
if grep -qix "$name" <<<"$existing" && [ "${FORCE:-0}" != 1 ]; then
  echo "Secret $name exists; set FORCE=1 to overwrite (values cannot be compared)." >&2; exit 2
fi
gh secret set --app agents -R "$repo" "$name"   # reads the value from stdin
echo "secret $name set"
