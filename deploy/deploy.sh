#!/usr/bin/env bash
# Deploy a release to the robot's Pi 5 (conventions/deploy.md sections 2 and 3).
#
# Usage:
#   deploy/deploy.sh --host <user@host> --binaries <dir> [--no-start]
#
# <dir> holds the aarch64 release binaries (`runtime`, `robot-cli`, `candump-rotate`),
# `GIT_REV`, and `SHA256SUMS` (e.g. CI's `pi-binaries` artifact).
#
# Steps (deploy.md section 3):
#   1. Refuse if runtime.service is active (until `api` exists, we cannot query whether
#      a drive is enabled, so fail closed: operator stops runtime with drives disabled).
#   2. Copy binaries, deploy/ units and networkd files to /opt/robot/releases/<git-rev>/.
#   3. Verify every deployed binary and GIT_REV against SHA256SUMS on the Pi.
#   4. Install /etc/robot/skeleton.yaml (safe write: temp, sync, rename) and systemd/networkd units.
#   5. Atomically switch /opt/robot/current via `ln -s` + `mv -T`.
#   6. Prune old releases, keeping the newest 3 (deploy.md section 2).
#   7. Unless --no-start: restart runtime.service and confirm its startup log reports the
#      expected git revision and skeleton sha256.
set -euo pipefail

REPO_ROOT=$(cd "$(dirname "$0")/.." && pwd)
HOST=""
BIN_DIR=""
NO_START=0

usage() {
  echo "usage: $0 --host <user@host> --binaries <dir> [--no-start]" >&2
  exit 2
}

while [ "$#" -gt 0 ]; do
  case "$1" in
    --host) HOST="${2:-}"; shift 2 ;;
    --binaries) BIN_DIR="${2:-}"; shift 2 ;;
    --no-start) NO_START=1; shift ;;
    -h|--help) usage ;;
    *) echo "unknown argument: $1" >&2; usage ;;
  esac
done

[ -n "$HOST" ] && [ -n "$BIN_DIR" ] || usage
[ -d "$BIN_DIR" ] || { echo "binaries directory not found: $BIN_DIR" >&2; exit 1; }

for req in runtime robot-cli candump-rotate GIT_REV SHA256SUMS; do
  [ -s "$BIN_DIR/$req" ] || { echo "missing required file in $BIN_DIR: $req" >&2; exit 1; }
done

SKEL="$REPO_ROOT/config/skeleton.yaml"
[ -s "$SKEL" ] || { echo "missing skeleton: $SKEL" >&2; exit 1; }

REV=$(tr -d '[:space:]' < "$BIN_DIR/GIT_REV")
[ -n "$REV" ] || { echo "empty GIT_REV" >&2; exit 1; }

if command -v sha256sum >/dev/null 2>&1; then
  SKEL_SHA=$(sha256sum "$SKEL" | awk '{print $1}')
else
  SKEL_SHA=$(shasum -a 256 "$SKEL" | awk '{print $1}')
fi

echo "Deploying rev $REV (skeleton sha256 $SKEL_SHA) to $HOST"

# Step 1: fail closed if runtime.service is active (no api status check yet).
STATE=$(ssh -o BatchMode=yes "$HOST" 'systemctl is-active runtime.service 2>/dev/null || true')
if [ "$STATE" = "active" ] || [ "$STATE" = "activating" ]; then
  echo "REFUSED: runtime.service is $STATE on $HOST." >&2
  echo "Until robot-cli can query the api for enabled drives, stop runtime.service with drives confirmed disabled first." >&2
  exit 1
fi

# Package a staging tarball locally so the copy is one SSH transfer.
STAGE=$(mktemp -d)
trap 'rm -rf "$STAGE"' EXIT
mkdir -p "$STAGE/bin" "$STAGE/deploy/systemd" "$STAGE/deploy/networkd"
cp "$BIN_DIR/runtime" "$BIN_DIR/robot-cli" "$BIN_DIR/candump-rotate" "$STAGE/bin/"
cp "$BIN_DIR/GIT_REV" "$STAGE/"
# Keep only the deployed files' entries in the manifest checked on the Pi.
grep -E '  (runtime|robot-cli|candump-rotate|GIT_REV)$' "$BIN_DIR/SHA256SUMS" \
  | sed -E 's#  (runtime|robot-cli|candump-rotate)$#  bin/\1#' > "$STAGE/SHA256SUMS"
cp "$REPO_ROOT/deploy/systemd/"*.service "$STAGE/deploy/systemd/"
cp "$REPO_ROOT/deploy/networkd/"*.link "$REPO_ROOT/deploy/networkd/"*.network "$STAGE/deploy/networkd/"
cp "$SKEL" "$STAGE/skeleton.yaml"

cat > "$STAGE/install.sh" <<'REMOTE'
#!/usr/bin/env bash
set -euo pipefail
REV="$1"
SKEL_SHA="$2"
TMP="$3"
NO_START="$4"

trap 'rm -rf "$TMP"' EXIT

# Verify checksums before touching /opt/robot.
(cd "$TMP" && sha256sum -c SHA256SUMS)
ACTUAL_SKEL_SHA=$(sha256sum "$TMP/skeleton.yaml" | awk '{print $1}')
[ "$ACTUAL_SKEL_SHA" = "$SKEL_SHA" ] || { echo "skeleton sha256 mismatch on Pi"; exit 1; }

# Step 2: install into /opt/robot/releases/<rev>.
REL="/opt/robot/releases/$REV"
install -d -m 755 /opt/robot/releases /etc/robot /var/lib/robot /var/lib/robot/sessions /var/lib/robot/candump
chown robot:robot /var/lib/robot /var/lib/robot/sessions /var/lib/robot/candump
rm -rf "${REL}.new"
mkdir -p "${REL}.new/bin" "${REL}.new/deploy/systemd" "${REL}.new/deploy/networkd"
install -m 755 "$TMP/bin/runtime" "$TMP/bin/robot-cli" "$TMP/bin/candump-rotate" "${REL}.new/bin/"
install -m 644 "$TMP/GIT_REV" "$TMP/SHA256SUMS" "${REL}.new/"
install -m 644 "$TMP/deploy/systemd/"*.service "${REL}.new/deploy/systemd/"
install -m 644 "$TMP/deploy/networkd/"*.link "$TMP/deploy/networkd/"*.network "${REL}.new/deploy/networkd/"
(cd "${REL}.new" && sha256sum -c SHA256SUMS)
rm -rf "$REL"
mv "${REL}.new" "$REL"

# Step 4: safe-write /etc/robot/skeleton.yaml and install units/networkd files.
install -m 644 "$TMP/skeleton.yaml" /etc/robot/skeleton.yaml.new
sync -f /etc/robot/skeleton.yaml.new
mv /etc/robot/skeleton.yaml.new /etc/robot/skeleton.yaml

for f in "$REL/deploy/systemd/"*.service; do
  name=$(basename "$f")
  install -m 644 "$f" "/etc/systemd/system/${name}.new"
  sync -f "/etc/systemd/system/${name}.new"
  mv "/etc/systemd/system/${name}.new" "/etc/systemd/system/${name}"
done

mkdir -p /etc/systemd/network
for f in "$REL/deploy/networkd/"*.link "$REL/deploy/networkd/"*.network; do
  name=$(basename "$f")
  install -m 644 "$f" "/etc/systemd/network/${name}.new"
  sync -f "/etc/systemd/network/${name}.new"
  mv "/etc/systemd/network/${name}.new" "/etc/systemd/network/${name}"
done

# Step 5: atomic symlink switch (ln -s + mv -T; never ln -sfn).
ln -s "releases/$REV" /opt/robot/current.new
mv -T /opt/robot/current.new /opt/robot/current

# Step 6: keep the newest 3 releases.
CURRENT_TARGET=$(readlink -f /opt/robot/current)
KEEP=0
while IFS= read -r dir; do
  [ -n "$dir" ] || continue
  KEEP=$((KEEP + 1))
  if [ "$KEEP" -gt 3 ] && [ "$dir" != "$CURRENT_TARGET" ]; then
    rm -rf "$dir"
  fi
done < <(ls -1dt /opt/robot/releases/* 2>/dev/null || true)

systemctl daemon-reload
systemctl enable --now systemd-networkd.service
systemctl enable --now cpu-governor.service
systemctl enable --now candump@can0.service candump@can1.service

if [ "$NO_START" -eq 1 ]; then
  echo "Deploy complete (--no-start: runtime.service not started)."
  exit 0
fi

# Step 7: start runtime and verify git rev + skeleton sha256 in journald.
START_SINCE=$(date '+%Y-%m-%d %H:%M:%S')
systemctl enable runtime.service
systemctl restart runtime.service
systemctl is-active --quiet runtime.service

FOUND=0
for _ in 1 2 3 4 5 6 7 8 9 10; do
  if journalctl -u runtime.service --since "$START_SINCE" --no-pager \
      | grep -q "build ${REV}; skeleton /etc/robot/skeleton.yaml sha256 ${SKEL_SHA}"; then
    FOUND=1
    break
  fi
  sleep 0.5
done
if [ "$FOUND" -ne 1 ]; then
  echo "ERROR: runtime.service did not log expected build (${REV}) and skeleton (${SKEL_SHA})" >&2
  journalctl -u runtime.service --since "$START_SINCE" --no-pager >&2 || true
  exit 1
fi
echo "Verified runtime.service is active with rev $REV and skeleton sha256 $SKEL_SHA."
REMOTE
chmod +x "$STAGE/install.sh"

REMOTE_TMP="/tmp/robot-deploy-${REV}-$$"
ssh -o BatchMode=yes "$HOST" "mkdir -p '$REMOTE_TMP'"
COPYFILE_DISABLE=1 tar -C "$STAGE" -cf - . | ssh -o BatchMode=yes "$HOST" "tar -C '$REMOTE_TMP' -xf -"

# Steps 2 to 7 on the Pi.
if [ -t 0 ]; then
  ssh -t -o BatchMode=yes "$HOST" "sudo bash '$REMOTE_TMP/install.sh' '$REV' '$SKEL_SHA' '$REMOTE_TMP' '$NO_START'"
else
  ssh -o BatchMode=yes "$HOST" "sudo -S -p '' bash '$REMOTE_TMP/install.sh' '$REV' '$SKEL_SHA' '$REMOTE_TMP' '$NO_START'"
fi
