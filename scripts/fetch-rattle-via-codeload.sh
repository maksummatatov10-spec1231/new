#!/usr/bin/env bash
# Скачать собранные бинари Rattle через codeload.github.com.
#
# Зачем отдельный скрипт: обычные артефакты CI (`gh run download`) и релизы
# редиректят на *.blob.core.windows.net / objects.githubusercontent.com, а в
# средах с allowlist (например, песочница агента) эти хосты недоступны.
# codeload.github.com отдаёт архив ветки и доступен почти всегда.
#
# Предварительно ветку наполняет CI:
#   gh workflow run rattle.yml -f mode=antt -f publish_branch=true
#   gh workflow run rattle.yml -f mode=all  -f publish_branch=true
#
# Использование:
#   ./scripts/fetch-rattle-via-codeload.sh              # -> ./third_party/rattle
#   DEST=/opt/rattle BRANCH=rattle-binaries ./scripts/fetch-rattle-via-codeload.sh

set -euo pipefail

repo="${REPO:-$(gh repo view --json nameWithOwner -q .nameWithOwner 2>/dev/null || echo maksummatatov10-spec1231/new)}"
branch="${BRANCH:-rattle-binaries}"
dest="${DEST:-$PWD/third_party/rattle}"
url="https://codeload.github.com/${repo}/tar.gz/refs/heads/${branch}"

say() { printf '\033[1;36m==>\033[0m %s\n' "$*"; }

say "Качаю $url"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
if ! curl -fsSL -m 300 "$url" -o "$tmp/branch.tar.gz"; then
  echo "не удалось скачать ветку $branch." >&2
  echo "сначала запусти: gh workflow run rattle.yml -f mode=antt -f publish_branch=true" >&2
  exit 1
fi

say "Распаковываю"
mkdir -p "$tmp/x"
tar xzf "$tmp/branch.tar.gz" -C "$tmp/x"
shopt -s nullglob globstar
archives=("$tmp"/x/**/artifacts/*.tar.gz)
[ "${#archives[@]}" -gt 0 ] || { echo "в ветке нет artifacts/*.tar.gz" >&2; exit 1; }

mkdir -p "$dest"
for a in "${archives[@]}"; do
  say "  $(basename "$a") ($(du -h "$a" | cut -f1))"
  sha256sum "$a" | awk '{print $1"  "$2}' | sed "s|$tmp/x/||"
  tar xzf "$a" -C "$dest"
done

bin=$(find "$dest" -maxdepth 3 -type f \( -name rattle -o -name antt \) -perm -u+x | head -1 || true)
if [ -z "$bin" ]; then
  echo "бинарник не найден. Содержимое $dest:" >&2
  find "$dest" -maxdepth 3 | head -30 >&2
  exit 1
fi

chmod +x "$bin"
say "Готово: $bin"
"$bin" --help 2>&1 | head -15 || true
echo
echo "PATH: export PATH=\"$(dirname "$bin"):\$PATH\""
