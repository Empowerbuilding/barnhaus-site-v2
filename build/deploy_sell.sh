#!/bin/bash
KEY=$(grep -oE '1\|[A-Za-z0-9]{40,}' /home/mitch/.openclaw/workspace/TOOLS.md | head -1)
curl -s -X POST "http://206.189.223.135:8000/api/v1/deploy" \
  -H "Authorization: Bearer $KEY" \
  -H "Content-Type: application/json" \
  -d '{"uuid": "rkdivjhofxh0x0r9e7i8nyp2", "force": true}' | head -c 200
echo ""
