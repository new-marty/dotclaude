#!/bin/bash
# agy-statusline.sh — Antigravity CLI (agy) custom status line, matching Claude Code's statusline.sh.
# Receives agy's statusLine JSON on stdin and prints Catppuccin Mocha status lines:
#   Line 1: host | model | dir | git branch +staged ~modified | .claude sync
#   Line 2: ctx  ███░░...  NN%
#   Line 3:  5h  ███░░...  NN%  resets in ...
#   Line 4:  7d  ███░░...  NN%  resets in ...
set +e
input=$(cat)

# Colors — Catppuccin Mocha (same palette as statusline.sh)
C_BLUE='\033[38;2;137;180;250m'      # blue
C_GREEN='\033[38;2;166;227;161m'     # green
C_YELLOW='\033[38;2;249;226;175m'    # yellow
C_RED='\033[38;2;243;139;168m'       # red
C_MAUVE='\033[38;2;203;166;247m'     # mauve
C_PEACH='\033[38;2;250;179;135m'     # peach
C_SUBTEXT='\033[38;2;166;173;200m'   # subtext0
C_OVERLAY='\033[38;2;108;112;134m'   # overlay0
BOLD='\033[1m'
R='\033[0m'

build_bar() {
    local pct="$1" width="${2:-25}"
    [ "$pct" -lt 0 ] 2>/dev/null && pct=0
    [ "$pct" -gt 100 ] 2>/dev/null && pct=100
    local filled=$(( pct * width / 100 ))
    local bar="" i
    for (( i = 1; i <= width; i++ )); do
        if [ "$i" -le "$filled" ]; then bar="${bar}█"; else bar="${bar}░"; fi
    done
    printf '%s' "$bar"
}

format_seconds() {
    local diff="$1"
    if [ -z "$diff" ] || ! [ "$diff" -gt 0 ] 2>/dev/null; then
        return 1
    fi
    local days=$(( diff / 86400 ))
    local hours=$(( (diff % 86400) / 3600 ))
    local mins=$(( (diff % 3600) / 60 ))
    local result=""
    [ "$days" -gt 0 ] && result="${days}d "
    [ "$hours" -gt 0 ] && result="${result}${hours}h "
    [ "$mins" -gt 0 ] && result="${result}${mins}m"
    result="${result% }"
    printf '%s' "${result:-<1m}"
}

format_reset() {
    local secs="$1" when="$2"
    if [ -n "$secs" ] && [ "$secs" -gt 0 ] 2>/dev/null; then
        format_seconds "$secs"
        return 0
    fi
    if [ -n "$when" ] && [ "$when" != "null" ] && [ "${when#1970-01-01}" = "$when" ]; then
        local epoch=""
        # GNU date parses ISO 8601 with timezone offsets directly; BSD date needs -jf.
        epoch=$(date -d "$when" "+%s" 2>/dev/null || echo "")
        if [ -z "$epoch" ]; then
            local clean="${when%%.*}"
            clean="${clean%Z}"
            if [ "${clean#*[+-]}" != "$clean" ] && [[ "$clean" =~ ^([0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2})([+-][0-9]{2}):?([0-9]{2})$ ]]; then
                epoch=$(date -jf "%Y-%m-%dT%H:%M:%S%z" "${BASH_REMATCH[1]}${BASH_REMATCH[2]}${BASH_REMATCH[3]}" "+%s" 2>/dev/null || echo "")
            else
                epoch=$(TZ=UTC date -jf "%Y-%m-%dT%H:%M:%S" "$clean" "+%s" 2>/dev/null || echo "")
            fi
        fi
        if [ -n "$epoch" ]; then
            local diff=$(( epoch - $(date "+%s") ))
            if [ "$diff" -gt 0 ] 2>/dev/null; then
                format_seconds "$diff"
                return 0
            fi
        fi
    fi
    return 1
}

MODEL=$(printf '%s' "$input" | jq -r '.model.display_name // .model.id // empty' 2>/dev/null)
MODEL_ID=$(printf '%s' "$input" | jq -r '.model.id // .model.display_name // empty' 2>/dev/null)
EFFORT=$(printf '%s' "$input" | jq -r '.model.effort // empty' 2>/dev/null)
DIR=$(printf '%s' "$input" | jq -r '.workspace.current_dir // .cwd // empty' 2>/dev/null)
PCT=$(printf '%s' "$input" | jq -r '(.context_window.used_percentage // 0) | floor' 2>/dev/null)
AGENT_STATE=$(printf '%s' "$input" | jq -r '.agent_state // empty' 2>/dev/null)

[ -z "$MODEL" ] && MODEL="${AGENT_STATE:-agy}"
[ -z "$PCT" ] && PCT=0
[ "$PCT" -lt 0 ] 2>/dev/null && PCT=0
[ "$PCT" -gt 100 ] 2>/dev/null && PCT=100

# Avoid duplicating effort when display_name already contains "(High)" etc.
effort_s=""
if [ -n "$EFFORT" ]; then
    eff_lc=$(printf '%s' "$EFFORT" | tr '[:upper:]' '[:lower:]')
    case "$(printf '%s' "$MODEL" | tr '[:upper:]' '[:lower:]')" in
        *"($eff_lc)"*) ;;
        *) effort_s=" ${C_SUBTEXT}${EFFORT}${R}" ;;
    esac
fi

SYNC_DIR="${CLAUDE_SYNC_DIR:-$HOME/.claude}"
sep="${C_OVERLAY}|${R}"
host_s="${C_SUBTEXT}$(hostname -s 2>/dev/null)${R} ${sep} "
model_s="${C_BLUE}${MODEL}${R}${effort_s}"
dir_s="${C_YELLOW}${DIR}${R}"

CLAUDE_SYNC=""
if [ -d "$SYNC_DIR/.git" ]; then
    if [ -n "$(git -C "$SYNC_DIR" ls-files --unmerged 2>/dev/null | head -1)" ]; then
        CLAUDE_SYNC=" ${sep} ${BOLD}${C_RED}⚠ .claude CONFLICT${R}"
    elif [ "$(git -C "$SYNC_DIR" config dotclaude.role 2>/dev/null)" = pull-only ]; then
        behind=$(git -C "$SYNC_DIR" rev-list --count 'HEAD..@{u}' 2>/dev/null || echo 0)
        parts=""
        [ "$(git -C "$SYNC_DIR" branch --show-current 2>/dev/null)" != main ] && parts="local"
        [ "${behind:-0}" -gt 0 ] && parts="${parts:+$parts }⇣${behind}"
        [ -n "$parts" ] && CLAUDE_SYNC=" ${sep} ${C_YELLOW}.claude ${parts}${R}"
    else
        ahead=$(git -C "$SYNC_DIR" rev-list --count '@{u}..HEAD' 2>/dev/null || echo 0)
        [ "${ahead:-0}" -gt 0 ] && CLAUDE_SYNC=" ${sep} ${C_YELLOW}.claude ⇡${ahead}${R}"
        if [ -f "$SYNC_DIR/.git/claude-sync-diverged" ]; then
            CLAUDE_SYNC=" ${sep} ${BOLD}${C_RED}⚠ .claude DIVERGED${R}"
        fi
        if [ -f "$SYNC_DIR/.git/claude-sync-commit-failed" ]; then
            CLAUDE_SYNC=" ${sep} ${BOLD}${C_RED}⚠ .claude COMMIT FAILED${R}"
        fi
    fi
fi

GIT_INFO=""
if [ -n "$DIR" ] && git -C "$DIR" rev-parse --git-dir >/dev/null 2>&1; then
    BRANCH=$(git -C "$DIR" branch --show-current 2>/dev/null)
    [ -z "$BRANCH" ] && BRANCH=$(git -C "$DIR" rev-parse --short HEAD 2>/dev/null)
    STAGED=$(git -C "$DIR" diff --cached --numstat 2>/dev/null | wc -l | tr -d ' ')
    MODIFIED=$(git -C "$DIR" diff --numstat 2>/dev/null | wc -l | tr -d ' ')
    git_detail=""
    [ "${STAGED:-0}" -gt 0 ] && git_detail="${git_detail}${C_GREEN}+${STAGED}${R} "
    [ "${MODIFIED:-0}" -gt 0 ] && git_detail="${git_detail}${C_PEACH}~${MODIFIED}${R}"
    git_detail="${git_detail% }"
    if [ -n "$git_detail" ]; then
        GIT_INFO=" ${sep} ${C_BLUE}${BRANCH}${R} ${git_detail}"
    else
        GIT_INFO=" ${sep} ${C_BLUE}${BRANCH}${R}"
    fi
fi

# --- Line 1: Host | Model | Dir | Git | .claude sync ---
printf '%b\n' "${host_s}${model_s} ${sep} ${dir_s}${GIT_INFO}${CLAUDE_SYNC}"

# --- Line 2: Context bar ---
ctx_bar=$(build_bar "$PCT" 25)
printf '%b\n' "${C_SUBTEXT}ctx${R}  ${C_BLUE}${ctx_bar}${R}  ${C_BLUE}${PCT}%${R}"

# --- Lines 3-4: Quota bars (Gemini bucket by default, 3P bucket when running Claude/GPT in agy) ---
bucket_prefix="gemini"
case "$(printf '%s' "$MODEL_ID" | tr '[:upper:]' '[:lower:]')" in
    *claude*|*gpt*|*opus*|*sonnet*|*haiku*|o[134]-*|o[134]) bucket_prefix="3p" ;;
esac

print_quota_line() {
    local label="$1" key="$2" color="$3"
    local raw
    raw=$(printf '%s' "$input" | jq -r --arg k "$key" '
        .quota[$k] | select(. != null and (.remaining_fraction | type == "number"))
        | "\(((1 - .remaining_fraction) * 100 + 0.5) | floor) \((.reset_in_seconds // 0) | floor) \(.reset_time // "")"
    ' 2>/dev/null)
    [ -z "$raw" ] && return 0
    local used secs when bar reset_str
    read -r used secs when <<< "$raw"
    [ "$used" -lt 0 ] 2>/dev/null && used=0
    [ "$used" -gt 100 ] 2>/dev/null && used=100
    bar=$(build_bar "$used" 25)
    if reset_str=$(format_reset "$secs" "$when"); then
        printf '%b\n' "${C_SUBTEXT}${label}${R}  ${color}${bar}${R}  ${color}${used}%${R}  ${C_OVERLAY}resets in ${reset_str}${R}"
    else
        printf '%b\n' "${C_SUBTEXT}${label}${R}  ${color}${bar}${R}  ${color}${used}%${R}"
    fi
}

print_quota_line " 5h" "${bucket_prefix}-5h" "$C_MAUVE"
print_quota_line " 7d" "${bucket_prefix}-weekly" "$C_PEACH"
