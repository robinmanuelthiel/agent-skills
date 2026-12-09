#!/usr/bin/env bash
# Set repository-level Agents variables/secrets without leaking values.
# Usage:
#   set-agents-config.sh var    OWNER/REPO NAME VALUE      (non-sensitive only)
#   printf %s "$VALUE" | set-agents-config.sh secret OWNER/REPO NAME   (reads stdin)
# Refuses to overwrite an existing secret/variable unless FORCE=1.
set -euo pipefail

kind=${1:?kind: var|secret}; repo=${2:?OWNER/REPO}; name=${3:?NAME}

case "$kind" in
  var)
    value=${4:?VALUE}
    if out=$(gh api "repos/$repo/agents/variables/$name" 2>&1); then
      [ "${FORCE:-0}" = 1 ] || { echo "Variable $name exists; set FORCE=1 to update." >&2; exit 2; }
      gh api --method PATCH "repos/$repo/agents/variables/$name" -f value="$value" >/dev/null
    elif grep -q "404" <<<"$out"; then
      gh api --method POST "repos/$repo/agents/variables" -f name="$name" -f value="$value" >/dev/null
    else
      echo "Lookup failed (not treated as absent): $out" >&2; exit 1  # 403/network etc.
    fi
    echo "variable $name set" ;;
  secret)
    if gh secret list --app agents -R "$repo" --json name -q '.[].name' | grep -qx "$name" \
       && [ "${FORCE:-0}" != 1 ]; then
      echo "Secret $name exists; set FORCE=1 to overwrite." >&2; exit 2
    fi
    gh secret set --app agents -R "$repo" "$name"   # value from stdin, never argv
    echo "secret $name set" ;;
  *) echo "unknown kind $kind" >&2; exit 64 ;;
esac
