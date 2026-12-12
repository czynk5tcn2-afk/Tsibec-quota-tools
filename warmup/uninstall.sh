#!/bin/zsh
LABEL=com.tsibec.quota-warmup
launchctl bootout gui/$(id -u)/$LABEL 2>/dev/null || true
rm -f ~/Library/LaunchAgents/$LABEL.plist
rm -rf "$HOME/Library/Application Support/quota-warmup"
echo "Removed."
