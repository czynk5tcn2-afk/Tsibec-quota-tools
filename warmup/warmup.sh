#!/bin/zsh
# Sends one tiny prompt to each AI CLI you use, so its 5-hour usage window starts now.
# launchd runs this at the times you pick (see install.sh). It never runs on a server:
# it uses the CLIs already signed in on this Mac, and stores no credentials.
# It does not give you more usage. It only moves when the window resets.
LOG=~/Library/Logs/quota-warmup.log
log() { print -r -- "$(date '+%F %T') $*" >> $LOG }
PROMPT="Reply with the single word OK."

# Where a CLI lives. Codex also ships inside the ChatGPT desktop app.
find_tool() {
  command -v $1 2>/dev/null && return 0
  local app=/Applications/ChatGPT.app/Contents/Resources/codex-cli/CodexCLI.app/Contents/MacOS/codex
  [[ $1 == codex && -x $app ]] && { print -r -- $app; return 0 }
  return 1
}

run() {  # run NAME ARGS...: give each CLI 3 minutes, then stop it
  local name=$1; shift
  local bin; bin=$(find_tool $name) || { log "$name not found"; return 0 }
  local out; out=$(mktemp)
  $bin "$@" > $out 2>&1 < /dev/null &
  local pid=$!
  for s in {1..36}; do kill -0 $pid 2>/dev/null || break; sleep 5; done
  kill -0 $pid 2>/dev/null && { kill $pid; sleep 2; kill -9 $pid 2>/dev/null }
  wait $pid && log "$name ok" || log "$name failed: $(tail -c 160 $out | tr '\n' ' ')"
  rm -f $out
}

# install.sh loads the functions above to find the CLIs; stop here when it does.
[[ $1 == --functions-only ]] && return 0

# Skip when offline.
curl -s -m 5 -o /dev/null https://www.gstatic.com/generate_204 || { log "offline, skipped"; exit 0 }

work=$(mktemp -d); cd $work
[[ " $WARMUP_TOOLS " == *" claude "* ]] && run claude -p "$PROMPT" --model haiku
[[ " $WARMUP_TOOLS " == *" codex "* ]]  && run codex exec --skip-git-repo-check -c model_reasoning_effort=low "$PROMPT"
cd /; rm -rf $work
