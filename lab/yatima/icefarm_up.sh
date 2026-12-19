#!/bin/bash
# Bring the iCEFARM stack back up after a reboot (lab/yatima/icefarm-startup.md).
#   lab/yatima/icefarm_up.sh                 status + plan only (changes nothing)
#   lab/yatima/icefarm_up.sh --go            start the EXISTING containers in order: db -> control -> worker
#                                       (exactly the configuration that ran before; nothing is recreated)
#   lab/yatima/icefarm_up.sh --go --health   ... then run the board health check on all boards
#   lab/yatima/icefarm_up.sh --compose       fallback when the containers no longer exist: Compose dry run
#   lab/yatima/icefarm_up.sh --compose --go  ... and really run `compose up` (project icefarm + the applied override)
# Without the override, Compose would recreate the worker from the upstream image (none of the bgm states such as timed-analog-measurement / clocked-digital-stream) and
# re-flash all boards. Never pass --build or --pull.
set -u
ICEFARM_DIR=${ICEFARM_DIR:-$HOME/Desktop/claude-swarm-icefarm/iCEFARM/docker}
REPO=$(cd "$(dirname "$0")/../.." && pwd)
LAB=$(cd "$(dirname "$0")" && pwd)
# The applied worker image is defined by this override (keep in sync with lab/yatima/README.md and icefarm/README.md):
ICEFARM_OVERRIDE=${ICEFARM_OVERRIDE:-$LAB/icefarm/icefarm_v4/compose.override.v4.yml}
C="docker compose -p icefarm -f $ICEFARM_DIR/compose.yml -f $ICEFARM_OVERRIDE"
SERIALS=$(grep -v "removed:" "$LAB/boards.yaml" | grep -o "serial: [0-9A-F]*" | awk '{print $2}' | xargs)   # boards.yaml (the only list), boards not removed
NB=$(echo $SERIALS | wc -w)   # boards expected
MODE=start; GO=0; HEALTH=0
for a in "$@"; do case $a in --go) GO=1;; --health) HEALTH=1;; --compose) MODE=compose;; *) echo "unknown option $a"; exit 2;; esac; done

echo "== boards on USB: $(ls /dev/ttyACM* 2>/dev/null | wc -l) serial ports, $(lsusb | grep -c 2e8a:) RP2350 devices (expect $NB and $NB)"
systemctl is-active --quiet docker || { echo "docker is not running: sudo systemctl start docker"; exit 1; }
echo "== containers"
docker ps -a --filter name=icefarm- --format '   {{.Names}}\t{{.Image}}\t{{.Status}}'
echo "== applied override: $ICEFARM_OVERRIDE ($(grep -m1 'image:' "$ICEFARM_OVERRIDE" | xargs))"
want=$(grep -m1 'image:' "$ICEFARM_OVERRIDE" | awk '{print $2}')
have=$(docker inspect -f '{{.Config.Image}}' icefarm-worker-1 2>/dev/null || echo none)
[ "$have" = "$want" ] || echo "!! worker container image ($have) differs from the override ($want): check before starting"

wait_ready() {
  echo "== waiting for the worker ($NB ReadyState boards and $NB devices available, max 5 min)"
  local since=$1 n=0 a=0
  for i in $(seq 1 100); do
    n=$(docker logs --since "$since" icefarm-worker-1 2>&1 | grep -c "state is now ReadyState")
    a=$(docker exec icefarm-db-1 psql -U postgres -p 5433 -At -c "select count(*) from device where device_status='available';" 2>/dev/null || echo 0)
    [ "$n" -ge $NB ] && [ "${a:-0}" -ge $NB ] && break
    sleep 3
  done
  echo "ReadyState lines since start: $n (expect $NB); devices available: $a (expect $NB)"
  docker exec icefarm-db-1 psql -U postgres -p 5433 -At -c "select id, device_status from device order by id;"
}

if [ $MODE = compose ]; then
  echo "== compose dry run"; $C up -d --no-build --pull never --dry-run || exit 1
  [ $GO = 1 ] || { echo "dry run only. Run for real: $0 --compose --go"; exit 0; }
  t0=$(date -Iseconds); $C up -d --no-build --pull never || exit 1; wait_ready "$t0"
else
  for c in icefarm-db-1 icefarm-control-1 icefarm-worker-1; do
    docker inspect "$c" >/dev/null 2>&1 || { echo "!! container $c does not exist: use $0 --compose"; exit 1; }
  done
  [ $GO = 1 ] || { echo "plan: docker start icefarm-db-1 (wait healthy) -> icefarm-control-1 -> icefarm-worker-1. Run: $0 --go"; exit 0; }
  t0=$(date -Iseconds)
  docker start icefarm-db-1 >/dev/null
  for i in $(seq 1 40); do [ "$(docker inspect -f '{{.State.Health.Status}}' icefarm-db-1)" = healthy ] && break; sleep 2; done
  echo "db: $(docker inspect -f '{{.State.Health.Status}}' icefarm-db-1)"
  docker start icefarm-control-1 >/dev/null && sleep 3
  docker start icefarm-worker-1 >/dev/null
  wait_ready "$t0"
fi
docker ps --filter name=icefarm- --format '   {{.Names}}\t{{.Image}}\t{{.Status}}'
[ $HEALTH = 1 ] || exit 0
echo "== health check, all boards (each reserves its board briefly through iCEFARM)"
for s in $SERIALS; do printf "%s " "$s"; "$REPO/tools/hardware_checks/health_check_serial.sh" "$s" 2>&1 | grep -E "evaluations passed|FAIL|Exception" | tail -1; done
