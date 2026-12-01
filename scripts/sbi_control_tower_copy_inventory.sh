#!/usr/bin/env bash
# Read-only inventory of embedded Control Tower's actual HTML copy source.
set -Eeuo pipefail
umask 077
echo '=== SBI CONTROL TOWER COPY SOURCE INVENTORY ==='
CADDY=aws_lightsail-caddy-1
MAIN="$(sudo docker ps --format '{{.Names}}' | grep -E '^sbi-reports-main-[a-f0-9]{12}$' || true)"
test "$(printf '%s\n' "$MAIN" | sed '/^$/d' | wc -l | tr -d ' ')" = 1 || {
  echo 'STOP_MAIN_CONTAINER_NOT_UNIQUE'; exit 1; }
sudo docker exec "$CADDY" grep -Fq "$MAIN:8080" /etc/caddy/Caddyfile || {
  echo 'STOP_MAIN_GATEWAY_NOT_VERIFIED'; exit 1; }
sudo docker exec -i -w /app "$MAIN" python -B - <<'PY'
from app import app
import inspect
import pathlib
import re
import html
route = next((r for r in app.url_map.iter_rules() if r.rule == "/control-tower" and "GET" in r.methods),None)
if route is None:
    print("SBI_TOWER_ROUTE=NOT_FOUND")
    raise SystemExit(1)
print("SBI_TOWER_ROUTE=FOUND")
view=app.view_functions.get(route.endpoint)
p=inspect.getsourcefile(view) if view else None
print("SBI_TOWER_VIEW_FILE="+("FOUND" if p and pathlib.Path(p).is_file() else "NOT_ACCESSIBLE"))
folder=pathlib.Path(p).parent if p else pathlib.Path("/app")
# Do not emit paths or actual source/user text. Limit to UI template files.
candidates=[]
for root in (folder, pathlib.Path("/app/templates"), pathlib.Path("/app")):
    if not root.is_dir(): continue
    for fp in root.glob("*.html"):
        if fp not in candidates and fp.is_file() and len(candidates)<80:
            candidates.append(fp)
selected=[v for v in candidates if "tower" in v.name.lower() or "workspace" in v.name.lower()]
if not selected:
    print("SBI_TOWER_HTML_TEMPLATE=NOT_IDENTIFIED")
    print("SBI_TOWER_LONG_TEXT_REVIEW=SOURCE_DISCOVERY_REQUIRED")
else:
    print("SBI_TOWER_HTML_TEMPLATE=FOUND")
    count=0
    for fp in selected:
        try: s=fp.read_text(encoding="utf-8")
        except (OSError,UnicodeDecodeError):continue
        for v in re.findall(r"<(?:p|small|label|li|h2|h3)\b[^>]*>([\s\S]*?)</(?:p|small|label|li|h2|h3)>",s,re.I):
            t=html.unescape(re.sub(r"<[^>]*>","",v)).strip()
            if len(re.sub(r"\s+"," ",t))>120:count+=1
    print("SBI_TOWER_LONG_TEXT_COUNT="+str(count))
    print("SBI_TOWER_LONG_TEXT_REVIEW=READY")
print("SBI_TOWER_FINANCIAL_APPLY=LOCKED")
print("SBI_TOWER_DATABASE_WRITES=NONE")
print("SBI_TOWER_FILES_MODIFIED=NONE")
PY
