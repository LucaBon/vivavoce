#!/usr/bin/env bash
# Start the container image and use it the way a household does.
#
#   docker build -t vivavoce:smoke . && tools/docker_smoke.sh vivavoce:smoke
#
# Run by ci.yml on every variant and by release.yml before anything is
# published: a build proves the layers assemble, and nothing else. Checked:
#
#   1. the container starts and answers over HTTPS with no music server;
#   2. `docker stop` ends it promptly and with exit code 0. PID 1 ignores a
#      signal it does not handle, so a regression there is ten seconds of
#      waiting and a SIGKILL — in the middle of a write, if there is one;
#   3. started again on the same volume with VIVAVOCE_CERT_HOSTS set, the
#      certificate it SERVES names the new host, and the CA is the same one:
#      a new CA means reinstalling it on every phone.
#
# No init (`docker run` without --init): that is how DEPLOY.md starts it, and
# the harder of the two cases.
set -euo pipefail

image=${1:?usage: docker_smoke.sh <image>}
max_stop=${MAX_STOP_SECONDS:-5}   # docker gives up and kills at 10
name="vivavoce-smoke-$$"
volume="$name-data"
new_host=192.168.77.77

cleanup() {
  docker rm -f "$name" >/dev/null 2>&1 || true
  docker volume rm "$volume" >/dev/null 2>&1 || true
}
trap cleanup EXIT

fail() {
  echo "::error::$1"
  docker logs "$name" 2>&1 | tail -50 || true
  exit 1
}

# start [docker run options...] — and wait until the page answers. "/" and not
# "/tls": with no music server it is the setup page that is up, and "/" is the
# one address both it and the app answer.
start() {
  # A closed port as the LMS: with none given the container would search the
  # network, and find a real hi-fi on a developer's machine.
  # No model downloads either: they are hundreds of MB from somebody else's
  # server, and what is on trial here is the image.
  docker run -d --name "$name" -v "$volume:/data" -p 127.0.0.1::8730 \
    -e VIVAVOCE_LMS=http://127.0.0.1:9 \
    -e VIVAVOCE_WAKEWORD_NO_DOWNLOAD=1 -e HF_HUB_OFFLINE=1 \
    "$@" "$image" >/dev/null
  address=$(docker port "$name" 8730/tcp | head -n1)
  for _ in $(seq 1 60); do
    if [ "$(docker inspect -f '{{.State.Running}}' "$name")" != "true" ]; then
      fail "the container exited during start-up"
    fi
    if curl -fsk -m 5 -o /dev/null "https://$address/"; then
      return
    fi
    sleep 1
  done
  fail "nothing answered on /"
}

# stop — timed, and the exit code has to be the server's own.
stop() {
  local before after took code
  before=$(date +%s%N)
  docker stop "$name" >/dev/null
  after=$(date +%s%N)
  took=$(( (after - before) / 1000000 ))
  code=$(docker inspect -f '{{.State.ExitCode}}' "$name")
  [ "$code" = 0 ] || fail "docker stop left exit code $code (137 is SIGKILL)"
  [ "$took" -lt $((max_stop * 1000)) ] || fail "docker stop took ${took} ms"
  echo "docker stop: ${took} ms, exit code 0"
}

# The certificate as a phone receives it, not as it lies in the volume.
served_names() {
  local pem
  pem=$(openssl s_client -connect "$address" </dev/null 2>/dev/null)
  openssl x509 -noout -ext subjectAltName <<<"$pem"
}

ca_fingerprint() {
  docker exec "$name" sha256sum /data/ca.pem | cut -d' ' -f1
}

start
echo "starts and answers without a music server"
names=$(served_names)
if grep -qF "$new_host" <<<"$names"; then
  fail "the first certificate already names $new_host: nothing to test"
fi
ca=$(ca_fingerprint)
stop
docker rm "$name" >/dev/null

start -e VIVAVOCE_CERT_HOSTS="$new_host"
names=$(served_names)
grep -qF "$new_host" <<<"$names" || fail "the certificate does not name $new_host: $names"
[ "$(ca_fingerprint)" = "$ca" ] || fail "the restart replaced the CA the phones installed"
echo "VIVAVOCE_CERT_HOSTS changed: new certificate, same CA"
stop
echo "OK: $image"
