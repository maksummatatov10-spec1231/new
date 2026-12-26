#!/usr/bin/env bash
# Скачать уже собранный Rattle (или AnTT) из GitHub Actions этого репозитория.
#
# Зачем: сама сборка требует 32 GiB RAM и 4–6 часов, поэтому она делается в CI,
# а локально/в песочнице мы просто забираем артефакт через gh CLI.
#
# Использование:
#   ./scripts/fetch-rattle-artifact.sh               # последняя успешная сборка rattle
#   ./scripts/fetch-rattle-artifact.sh antt          # последний собранный AnTT
#   DEST=/opt/rattle ./scripts/fetch-rattle-artifact.sh

set -euo pipefail

what="${1:-rattle}"      # rattle | antt
dest="${DEST:-$PWD/third_party/rattle}"
repo="${REPO:-$(gh repo view --json nameWithOwner -q .nameWithOwner)}"
workflow="rattle.yml"

case "$what" in
  rattle) artifact="rattle-compiler" ;;
  antt)   artifact="antt-toolchain"  ;;
  *) echo "неизвестный аргумент: $what (ожидается rattle или antt)" >&2; exit 2 ;;
esac

command -v gh >/dev/null || { echo "нужен gh CLI" >&2; exit 1; }

echo "==> Ищу последний успешный запуск $workflow ($artifact)"
run_id=$(gh run list --repo "$repo" --workflow "$workflow" --status success --limit 50 \
          --json databaseId,displayTitle -q '.[0].databaseId')
[ -n "$run_id" ] || { echo "успешных запусков нет — запусти: gh workflow run $workflow -f mode=all" >&2; exit 1; }
echo "    run_id=$run_id"

mkdir -p "$dest"
echo "==> Скачиваю артефакт в $dest"
gh run download "$run_id" --repo "$repo" --name "$artifact" --dir "$dest"

echo "==> Распаковываю"
( cd "$dest" && for f in *.tar.gz; do [ -e "$f" ] || continue; tar xzf "$f"; done )

bin=$(find "$dest" -type f \( -name rattle -o -name antt \) -perm -u+x | head -1)
if [ -n "$bin" ]; then
  echo "==> Готово: $bin"
  "$bin" --help 2>&1 | head -10 || true
  echo
  echo "Добавь в PATH: export PATH=\"$(dirname "$bin"):\$PATH\""
else
  echo "бинарник не найден, содержимое $dest:" >&2
  find "$dest" -maxdepth 2 | head -20 >&2
  exit 1
fi
