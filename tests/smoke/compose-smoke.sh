#!/usr/bin/env bash
# Boot the full Compose stack with the first-boot helper, then a probe joined to
# it, and check both become healthy. Usage: tests/smoke/compose-smoke.sh [image]   (default dashynms-server:dev)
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
  --env-file "$work/full.env" -f "$root/compose/full/compose.yml" -f "$root/compose/full/compose.bootstrap.yml")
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
admin_password="$(secret)"
api_token="$(openssl rand -hex 32)"
# Compose mounts secret files with their host owner, so UID 1000 must read them.
mkdir -p "$work/secrets"
printf '%s\n' "$admin_password" >"$work/secrets/admin-password"
printf '%s\n' "$api_token" >"$work/secrets/dashynms-api-token"
chmod 0644 "$work/secrets/"*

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
# The bootstrap overlay reads ./secrets beside the templates; point it at the test's.
sed "s|\./secrets/|$work/secrets/|" "$root/compose/full/compose.bootstrap.yml" >"$work/compose.bootstrap.yml"
full[-1]="$work/compose.bootstrap.yml"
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

echo "Checking the first-boot helper"
api() { curl -s -o /dev/null -w '%{http_code}' -H "X-Auth-Token: $api_token" "$@"; }
code="$(api "http://127.0.0.1:${SMOKE_HTTP_PORT:-18080}/api/v0/system")"
[ "$code" = 200 ] || { echo "expected the bootstrap API token to read the API, got HTTP $code" >&2; exit 1; }
code="$(api -X POST -d '{"hostname":"device.example.net"}' "http://127.0.0.1:${SMOKE_HTTP_PORT:-18080}/api/v0/devices")"
[ "$code" = 403 ] || { echo "expected the bootstrap API token to be read-only, got HTTP $code" >&2; exit 1; }
users="$("${full[@]}" exec -T db mariadb -u librenms -p"$db_password" -N -e "SELECT username FROM users ORDER BY username" librenms | tr '\n' ' ')"
[ "$users" = "admin dashynms " ] || { echo "expected the users admin and dashynms, got: $users" >&2; exit 1; }
"${full[@]}" restart server >/dev/null
started=$SECONDS
wait_healthy "$server"
"${full[@]}" logs --no-color server >"$work/server.log"
grep -q 'first-boot helper skipped: LibreNMS already has users' "$work/server.log" ||
  { echo "the first-boot helper did not leave the existing users alone on restart" >&2; exit 1; }
if grep -qF -e "$admin_password" -e "$api_token" "$work/server.log"; then
  echo "the server log contains a bootstrap secret" >&2
  exit 1
fi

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
