#!/bin/bash
# Deploy the v2 staging site (dev.barnhaussteelbuilders.com)
KEY=$(awk -F': ' '/^## Coolify/{f=1} f&&/^- API Key:/{print $2; exit}' /home/mitch/.openclaw/workspace/TOOLS.md)
curl -s -X POST "http://206.189.223.135:8000/api/v1/deploy" \
  -H "Authorization: Bearer $KEY" \
  -H "Content-Type: application/json" \
  -d '{"uuid": "busynj4ij0fet5l5sinu6i7l", "force": true}' | head -c 300
echo ""
