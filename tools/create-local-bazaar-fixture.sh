#!/usr/bin/env bash
set -euo pipefail

dest="${1:-/tmp/bazaar-filemanager-icons-fixture}"
command_name=""
if command -v brz >/dev/null 2>&1; then
  command_name="brz"
elif command -v bzr >/dev/null 2>&1; then
  command_name="bzr"
else
  echo "error: neither brz nor bzr is installed" >&2
  exit 1
fi

rm -rf "$dest"
mkdir -p "$dest/work"
cd "$dest/work"

export BRZ_EMAIL="Reaper <JohnGrimmReaper@disroot.org>"
export BZR_EMAIL="Reaper <JohnGrimmReaper@disroot.org>"

"$command_name" init
mkdir -p src build
echo 'int main(void) { return 0; }' > src/main.c
"$command_name" add src/main.c
"$command_name" commit -m 'Initial Bazaar fixture'

echo 'int main(void) { return 1; }' > src/main.c
echo 'new file' > src/new.c
"$command_name" add src/new.c
echo 'scratch' > scratch.txt
echo 'ignored object' > build/cache.o
cat > .bzrignore <<'EOF_IGNORE'
build/
EOF_IGNORE

cat <<EOF_DONE
Created Bazaar/Breezy fixture at: $dest/work
Command used: $command_name

Useful commands:
  cd $dest/work
  $command_name status
  $command_name ignored || true
  $(dirname "$0")/inspect-status.py $dest/work
EOF_DONE
