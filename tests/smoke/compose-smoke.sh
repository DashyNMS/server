#!/usr/bin/env bash
# Boot the full Compose stack, then a probe joined to it, and check both become
# healthy. Usage: tests/smoke/compose-smoke.sh [image]   (default dashynms-server:dev)
# Set KEEP_STACK=1 to leave the containers running afterwards.
set -euo pipefail

root="$(cd "$(dirname "$0")/../.." && pwd)"
image="${1:-dashynms-server:dev}"
timeout="${SMOKE_TIMEOUT:-300}"
work="$(mktemp -d)"
# Unique project names keep the test, and its cleanup, away from real deployments.
project="dashynms-smoke-$(openssl rand -hex 4)"
export SMOKE_NETWORK="${project}_default"
full=(docker compose --project-name "$project" --project-directory "$root/compose/full"
  --env-file "$work/full.env" -f "$root/compose/full/compose.yml")
probe=(docker compose --project-name "$project-probe" --project-directory "$root/compose/probe"
  --env-file "$work/probe.env" -f "$root/compose/probe/compose.yml" -f "$root/tests/smoke/probe-network.yml")

cleanup() {
  status=$?
  if [ "$status" -ne 0 ]; then
    echo "::group::container logs"
    "${full[@]}" logs --no-color --tail 200 || true
    "${probe[@]}" logs --no-color --tail 200 || true
    echo "::endgroup::"
  fi
  if [ "${KEEP_STACK:-0}" != 1 ]; then
    "${probe[@]}" down -v --remove-orphans >/dev/null 2>&1 || true
    "${full[@]}" down -v --remove-orphans >/dev/null 2>&1 || true
  fi
  rm -rf "$work"
  exit "$status"
}
trap cleanup EXIT

secret() { openssl rand -hex 24; }
app_key="base64:$(openssl rand -base64 32)"
db_password="$(secret)"
redis_password="$(secret)"

cat >"$work/full.env" <<EOF
COMPOSE_PROFILES=db,redis
DASHYNMS_IMAGE=${image%:*}
DASHYNMS_VERSION=${image##*:}
APP_KEY=$app_key
DB_PASSWORD=$db_password
REDIS_PASSWORD=$redis_password
RRDCACHED_LISTEN=0.0.0.0:42217
HTTP_PORT=${SMOKE_HTTP_PORT:-18080}
PROBE_BIND=127.0.0.1
EOF
cat >"$work/probe.env" <<EOF
DASHYNMS_IMAGE=${image%:*}
DASHYNMS_VERSION=${image##*:}
APP_KEY=$app_key
DB_HOST=db
DB_PASSWORD=$db_password
REDIS_HOST=redis
REDIS_PASSWORD=$redis_password
RRDCACHED_SERVER=server:42217
NODE_ID=smoke-probe.example.net
EOF

echo "Checking every Compose template renders"
"${full[@]}" config -q
"${full[@]}" -f "$root/compose/full/compose.remote-probes.yml" config -q
"${probe[@]}" config -q
for dir in full probe; do
  # The shipped examples must render once their blanks are filled.
  sed -e "s|^APP_KEY=$|APP_KEY=$app_key|" -e 's|^\([A-Z_]*PASSWORD\)=$|\1=example|' \
    -e 's|^PROBE_BIND=$|PROBE_BIND=192.0.2.10|' "$root/compose/$dir/.env.example" >"$work/example.env"
  docker compose --project-name "$project-example" --project-directory "$root/compose/$dir" --env-file "$work/example.env" \
    -f "$root/compose/$dir/compose.yml" config -q
done

wait_healthy() {
  local container="$1" deadline=$((SECONDS + timeout)) state
  while :; do
    state="$(docker inspect -f '{{.State.Health.Status}} {{.State.Status}} {{.RestartCount}}' "$container")"
    case "$state" in
      "healthy running 0") echo "$container healthy after $((SECONDS - started))s"; return 0 ;;
      *exited* | *" "[1-9]*) echo "$container failed: $state" >&2; return 1 ;;
    esac
    if [ "$SECONDS" -ge "$deadline" ]; then
      echo "$container not healthy within ${timeout}s: $state" >&2
      return 1
    fi
    sleep 2
  done
}

echo "Starting the full server"
started=$SECONDS
"${full[@]}" up -d --quiet-pull
server="$("${full[@]}" ps -q server)"
wait_healthy "$server"

echo "Checking the web UI"
code="$(curl -s -o /dev/null -w '%{http_code}' "http://127.0.0.1:${SMOKE_HTTP_PORT:-18080}/")"
[ "$code" = 302 ] || { echo "expected a redirect from the web UI, got HTTP $code" >&2; exit 1; }

# The poller check passes once the dispatcher files its first report, so retry.
echo "Running LibreNMS validation"
deadline=$((SECONDS + timeout))
until "${full[@]}" exec -T server php validate.php -m database,php,webserver,configuration,poller,rrd \
  >"$work/validate.txt" 2>&1; do
  if [ "$SECONDS" -ge "$deadline" ]; then
    cat "$work/validate.txt"
    echo "LibreNMS validation still failing after ${timeout}s" >&2
    exit 1
  fi
  sleep 10
done
cat "$work/validate.txt"

echo "Starting the probe"
started=$SECONDS
"${probe[@]}" up -d --quiet-pull
probe_container="$("${probe[@]}" ps -q probe)"
wait_healthy "$probe_container"

echo "Checking the probe dispatcher joined the central Redis queues"
deadline=$((SECONDS + 60))
until "${probe[@]}" logs --no-color probe | grep -q 'redis locks and queues'; do
  [ "$SECONDS" -lt "$deadline" ] || { echo "probe dispatcher did not start" >&2; exit 1; }
  sleep 2
done
echo "Checking the probe kept the node ID from .env"
"${probe[@]}" exec -T probe grep -qxF "NODE_ID='smoke-probe.example.net'" /run/dashynms/.env \
  || { echo "probe did not use NODE_ID from .env" >&2; exit 1; }

echo "Memory use just after start:"
docker stats --no-stream --format '  {{.Name}}: {{.MemUsage}}' "$server" "$probe_container"
echo "Smoke test passed: full server and probe are healthy"
