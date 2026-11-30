#!/usr/bin/env bash
# agy-statusline.sh renders host, model, dir, git, ctx, and 5h/7d quota bars.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
ROOT="$(cd "$HERE/.." && pwd)"
T=$(mktemp -d)
trap 'rm -rf "$T"' EXIT
fail() { echo "FAIL: $*"; exit 1; }
mkdir -p "$T/sync"

strip() { sed $'s/\033\\[[0-9;]*m//g'; }

# 1. Gemini model: uses gemini-5h and gemini-weekly buckets, does not duplicate "(High)" effort
out=$(jq -n '{
  cwd: "/tmp",
  model: {id: "Gemini 4 Neon (High)", display_name: "Gemini 4 Neon (High)", effort: "high"},
  workspace: {current_dir: "/tmp"},
  context_window: {used_percentage: 9.4},
  quota: {
    "gemini-5h": {remaining_fraction: 0.79, reset_in_seconds: 14688, reset_time: "2026-11-30T14:52:53Z"},
    "gemini-weekly": {remaining_fraction: 0.94, reset_in_seconds: 601488, reset_time: "2026-12-07T09:52:53Z"},
    "3p-5h": {remaining_fraction: 0.5, reset_in_seconds: 3600, reset_time: "2026-11-30T11:00:00Z"}
  }
}' | CLAUDE_SYNC_DIR="$T/sync" "$ROOT/agy-statusline.sh" | strip)

l1=$(printf '%s\n' "$out" | sed -n 1p)
l2=$(printf '%s\n' "$out" | sed -n 2p)
l3=$(printf '%s\n' "$out" | sed -n 3p)
l4=$(printf '%s\n' "$out" | sed -n 4p)

case "$l1" in "$(hostname -s) | Gemini 4 Neon (High) | /tmp"*) ;; *) fail "1 l1: $l1" ;; esac
case "$l1" in *"(High) high"*) fail "1 duplicate effort: $l1" ;; esac
case "$l2" in "ctx  "*"  9%") ;; *) fail "1 l2: $l2" ;; esac
case "$l3" in " 5h  "*"  21%  resets in 4h 4m") ;; *) fail "1 l3: $l3" ;; esac
case "$l4" in " 7d  "*"  6%  resets in 6d 23h 4m") ;; *) fail "1 l4: $l4" ;; esac
echo "ok 1: Gemini model renders host, model, ctx, 5h and 7d bars"

# 2. Claude/GPT model in agy: switches to 3p-5h and 3p-weekly, omits reset text for epoch 0
out2=$(jq -n '{
  cwd: "/tmp",
  model: {id: "claude-opus-5-5-high", display_name: "Claude Opus 5.5", effort: "high"},
  workspace: {current_dir: "/tmp"},
  context_window: {used_percentage: 40},
  quota: {
    "gemini-5h": {remaining_fraction: 0.1, reset_in_seconds: 3600},
    "3p-5h": {remaining_fraction: 1, reset_in_seconds: 0, reset_time: "1970-01-01T00:00:00Z"},
    "3p-weekly": {remaining_fraction: 0.89, reset_in_seconds: 546360, reset_time: "2026-12-07T00:00:00Z"}
  }
}' | CLAUDE_SYNC_DIR="$T/sync" "$ROOT/agy-statusline.sh" | strip)

l1=$(printf '%s\n' "$out2" | sed -n 1p)
l3=$(printf '%s\n' "$out2" | sed -n 3p)
l4=$(printf '%s\n' "$out2" | sed -n 4p)
case "$l1" in *"| Claude Opus 5.5 high | /tmp"*) ;; *) fail "2 l1 effort: $l1" ;; esac
case "$l3" in " 5h  "*"  0%") ;; *) fail "2 l3 3p-5h no reset: $l3" ;; esac
case "$l4" in " 7d  "*"  11%  resets in 6d 7h 46m") ;; *) fail "2 l4 3p-weekly: $l4" ;; esac
echo "ok 2: 3P model uses 3p buckets and hides unset reset time"

# 3. Authenticating / null model payload does not fail
out3=$(jq -n '{cwd: "/tmp", model: null, workspace: {current_dir: "/tmp"}, context_window: {used_percentage: 0}, agent_state: "authenticating"}' |
    CLAUDE_SYNC_DIR="$T/sync" "$ROOT/agy-statusline.sh" | strip)
case "$(printf '%s\n' "$out3" | sed -n 1p)" in *"| authenticating | /tmp"*) ;; *) fail "3 null model: $out3" ;; esac
echo "ok 3: authenticating payload with null model"
