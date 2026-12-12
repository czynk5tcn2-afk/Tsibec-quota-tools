#!/bin/zsh
# Installs the warmup as a launchd job for the current user.
#   zsh install.sh "06:00 11:10 16:20 21:30" "claude codex"
# Times are local, 24-hour. Run it again to change them; run uninstall.sh to remove it.
set -e
TIMES=${1:-"06:00 11:10 16:20 21:30"}
TOOLS=${2:-"claude codex"}
LABEL=com.tsibec.quota-warmup
D="$HOME/Library/Application Support/quota-warmup"   # launchd can't read ~/Documents, so copy the script out
mkdir -p "$D"; cp "${0:A:h}/warmup.sh" "$D/"
# launchd starts with a bare PATH, so give it the folders where each CLI was found
# (the same lookup warmup.sh uses, including Codex inside the ChatGPT app).
source "${0:A:h}/warmup.sh" --functions-only
PATHS=""
for t in ${=TOOLS}; do
  if bin=$(find_tool $t); then PATHS+="${bin:h}:"; else echo "Note: $t not found; the log will say so at each warmup."; fi
done
PATHS+="/usr/bin:/bin"
INTERVALS=""
for t in ${=TIMES}; do
  INTERVALS+="<dict><key>Hour</key><integer>$((10#${t%%:*}))</integer><key>Minute</key><integer>$((10#${t##*:}))</integer></dict>"
done
cat > ~/Library/LaunchAgents/$LABEL.plist <<PLIST
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>Label</key><string>$LABEL</string>
  <key>ProgramArguments</key><array>
    <string>/usr/bin/caffeinate</string><string>-i</string>
    <string>/bin/zsh</string><string>$D/warmup.sh</string>
  </array>
  <key>EnvironmentVariables</key><dict>
    <key>WARMUP_TOOLS</key><string>$TOOLS</string>
    <key>PATH</key><string>$PATHS</string>
  </dict>
  <key>StartCalendarInterval</key><array>$INTERVALS</array>
</dict></plist>
PLIST
launchctl bootout gui/$(id -u)/$LABEL 2>/dev/null || true
launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/$LABEL.plist
echo "Installed. Warmup at: $TIMES for: $TOOLS. Log: ~/Library/Logs/quota-warmup.log"
