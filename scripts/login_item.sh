#!/bin/zsh
# Add or remove Vocal.app as a login item. Usage: scripts/login_item.sh add|remove
set -euo pipefail
case "${1:-}" in
  add)    osascript -e 'tell application "System Events" to make login item at end with properties {path:"/Applications/Vocal.app", hidden:true}' ;;
  remove) osascript -e 'tell application "System Events" to delete login item "Vocal"' ;;
  *) echo "Usage: $0 add|remove" >&2; exit 1 ;;
esac
