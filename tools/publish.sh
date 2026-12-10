#!/bin/sh
# Regenerate the Warhawk status page and push it to Megatron's dashboard.
# Run after editing PLAN.md:  tools/publish.sh
set -eu
cd "$(dirname "$0")/.."
python3 tools/site.py | ssh datamike@megatron.local 'cat > ~/Projects/homelab/clanker-dashboard/warhawk.html'
printf 'published %s -> http://megatron.local:3000 (Warhawk tab)\n' "$(date '+%Y-%m-%d %H:%M %Z')"
