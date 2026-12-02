# Shared shell helpers for the DashyNMS Server entrypoint and healthcheck.
# shellcheck shell=sh
# Scripts that source this file use these paths.
# shellcheck disable=SC2034

DASHYNMS_RUN=/run/dashynms
DASHYNMS_ENV="$DASHYNMS_RUN/.env"
DASHYNMS_DATA=/data
DASHYNMS_IDENTITY="$DASHYNMS_DATA/config/identity.env"
DASHYNMS_RRDCACHED_SOCKET="unix:$DASHYNMS_RUN/rrdcached.sock"

log() {
  printf 'dashynms: %s\n' "$*" >&2
}

die() {
  log "error: $*"
  exit 1
}

is_true() {
  case "$(printf '%s' "${1:-}" | tr '[:upper:]' '[:lower:]')" in
    1 | true | yes | on) return 0 ;;
    *) return 1 ;;
  esac
}

# Print the value of the variable named $1.
value_of() {
  eval "printf '%s' \"\${$1:-}\""
}

# Fill VAR from VAR_FILE (Docker or Compose secrets). Setting both is an error.
load_secret() {
  _name="$1"
  _file="$(value_of "${_name}_FILE")"
  if [ -n "$_file" ]; then
    [ -z "$(value_of "$_name")" ] || die "set $_name or ${_name}_FILE, not both"
    [ -r "$_file" ] || die "${_name}_FILE points to $_file, which this container cannot read"
    _value="$(cat "$_file")"
    export "$_name=$_value"
    unset "${_name}_FILE"
  fi
}

require() {
  [ -n "$(value_of "$1")" ] || die "$1 is required in $DASHYNMS_MODE mode. $2"
}

# Write one KEY=value line in the format Laravel's phpdotenv reads. Single
# quotes are literal; values containing ' or \ use double quotes, escaping
# \, " and $ so nothing is interpolated.
env_line() {
  case "$2" in
    *"
"*) die "$1 must not contain a line break" ;;
    *"'"* | *\\*) printf '%s="%s"\n' "$1" "$(printf '%s' "$2" | sed -e 's/[\\"$]/\\&/g')" ;;
    *) printf "%s='%s'\n" "$1" "$2" ;;
  esac
}
