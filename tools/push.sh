#!/bin/sh
# Usage: push.sh "message" -> commits docs/ in UTC, runs the privacy gate, pushes. Stops without pushing on any finding.
set -e
cd "$(dirname "$0")/.."
export TZ=UTC
git config core.hooksPath tools/hooks
git add docs
git diff --cached --quiet || git commit -q -m "$1"
python3 tools/guard.py
git push -q origin HEAD:main
echo pushed
