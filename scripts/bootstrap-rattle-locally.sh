#!/usr/bin/env bash
# Локальная установка Rattle из исходников (anthropics/rattle).
#
# Запускать ТОЛЬКО на машине, которая проходит требования:
#   x86-64 Linux + AVX2, >= 12 ядер, >= 32 GiB RAM, >= 40 GB свободного диска,
#   gcc, rustup, Bazelisk (как `bazel`), git, bash >= 4.4, coreutils >= 8.31.
#
# Использование:
#   ./scripts/bootstrap-rattle-locally.sh            # сборка в ~/rattle-src
#   RATTLE_SRC=/opt/rattle ./scripts/bootstrap-rattle-locally.sh
#   JOBS=12 ./scripts/bootstrap-rattle-locally.sh
#
# Время: 4–6 часов на 12 ядрах. Сборка может молчать около часа — это нормально.

set -euo pipefail

RATTLE_REPO="${RATTLE_REPO:-https://github.com/anthropics/rattle.git}"
RATTLE_SHA="${RATTLE_SHA:-3237c1496bb7566637d2bacf51c67d8c984d4e56}"
RATTLE_SRC="${RATTLE_SRC:-$HOME/rattle-src}"
ANTT_TOOLCHAIN="nightly-2026-08-15"

say() { printf '\033[1;36m==>\033[0m %s\n' "$*"; }
die() { printf '\033[1;31mОШИБКА:\033[0m %s\n' "$*" >&2; exit 1; }

# --- требования -------------------------------------------------------------
say "Проверяю окружение"
[ "$(uname -s)" = "Linux" ] || die "нужен Linux (поддерживается только x86-64 Linux)"
[ "$(uname -m)" = "x86_64" ] || die "нужна архитектура x86-64, у тебя $(uname -m)"
grep -qw avx2 /proc/cpuinfo || die "процессор без AVX2 (README требует x86-64-v3)"

cores=$(nproc)
mem_gib=$(awk '/MemTotal/{printf "%d", $2/1024/1024}' /proc/meminfo)
disk_gib=$(df -BG --output=avail "$(dirname "$RATTLE_SRC")" | tail -1 | tr -dc '0-9')
say "ядер: $cores, RAM: ${mem_gib} GiB, свободно: ${disk_gib} GB"

[ "$mem_gib" -ge 30 ] || die "нужно >= 32 GiB RAM (сейчас ${mem_gib} GiB)"
[ "$disk_gib" -ge 40 ] || die "нужно >= 40 GB свободного диска (сейчас ${disk_gib} GB)"
[ "$cores" -ge 8 ] || say "предупреждение: меньше 12 ядер, сборка займёт больше 6 часов"

for tool in git curl gcc make tar; do
  command -v "$tool" >/dev/null || die "не найден $tool"
done

if ! command -v bazel >/dev/null; then
  die "не найден 'bazel'. Установи Bazelisk и положи его в PATH как bazel:
  https://bazel.build/install/bazelisk (rattle/.bazelversion = 9.3.1)"
fi
if ! command -v rustup >/dev/null; then
  die "не найден rustup. Поставь с https://rustup.rs, затем повтори запуск"
fi

# rustup ставит musl-target для bootstrap (компилятор статически линкуется с musl)
say "Добавляю target x86_64-unknown-linux-musl для $ANTT_TOOLCHAIN"
rustup target add x86_64-unknown-linux-musl --toolchain "$ANTT_TOOLCHAIN" \
  || rustup toolchain install "$ANTT_TOOLCHAIN" --profile minimal \
  && rustup target add x86_64-unknown-linux-musl --toolchain "$ANTT_TOOLCHAIN"

# --- исходники --------------------------------------------------------------
if [ -d "$RATTLE_SRC/.git" ]; then
  say "Обновляю исходники в $RATTLE_SRC"
  git -C "$RATTLE_SRC" fetch --depth=1 origin "$RATTLE_SHA"
  git -C "$RATTLE_SRC" checkout -q FETCH_HEAD
else
  say "Клонирую rattle @ ${RATTLE_SHA:0:10} в $RATTLE_SRC (~1 GB)"
  mkdir -p "$RATTLE_SRC"
  git init -q "$RATTLE_SRC"
  git -C "$RATTLE_SRC" remote add origin "$RATTLE_REPO"
  git -C "$RATTLE_SRC" fetch --depth=1 origin "$RATTLE_SHA"
  git -C "$RATTLE_SRC" checkout -q FETCH_HEAD
fi

# --- сборка ----------------------------------------------------------------
say "Stage 0–5: bootstrap (4–6 часов). Можно идти пить чай."
start=$(date +%s)
(
  cd "$RATTLE_SRC/rattle"
  ./bootstrap.sh
)
say "Готово за $(( ($(date +%s) - start) / 60 )) мин"

bin="$RATTLE_SRC/rattle/build/rattle"
[ -x "$bin" ] || die "не найден $bin — смотри лог выше"
say "Компилятор: $bin ($(file -b "$bin" 2>/dev/null || true))"

# --- установка в PATH -------------------------------------------------------
install_dir="${INSTALL_DIR:-$HOME/.local/bin}"
mkdir -p "$install_dir"
ln -sf "$bin" "$install_dir/rattle"
say "Ссылка: $install_dir/rattle"
case ":$PATH:" in
  *":$install_dir:"*) ;;
  *) say "Добавь в PATH: export PATH=\"$install_dir:\$PATH\"" ;;
esac

# --- проверка --------------------------------------------------------------
say "Проверяю компилятор"
"$bin" --help | head -5 || true

cat <<'EOF'

Дальше (из папки <src>/rattle):
  echo hello | bazel run //tests/programs/cat    # доказать и запустить программу
  bazel test //tests/runner/stack:stack_test     # запустить #[test] функции

Первая проверенная сборка — ~5 минут на 12 ядрах.
Быстрая итерация без доказательств:
  bazel build --output_groups=code //library/{core,os,access,heap,global,alloc,std}
  build/rattle build --unproved ...
EOF
