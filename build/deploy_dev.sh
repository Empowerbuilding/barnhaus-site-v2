#!/bin/bash
# Deploy the v2 staging site (dev.barnhaussteelbuilders.com)
KEY=*** -oE '1\|[A-Za-z0-9]{40,}' /home/mitch/.openclaw/workspace/TOOLS.md | head -1)
curl -s -X POST "http://206.189.223.135:8000/api/v1/deploy" \
  -H "Authorization: Bearer $KEY" \
  -H "Content-Type: application/json" \
  -d '{"uuid": "busynj4ij0fet5l5sinu6i7l", "force": true}' | head -c 300
echo ""
