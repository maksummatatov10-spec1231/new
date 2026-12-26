#!/usr/bin/env bash
# Собрать пример Rattle (без доказательств): ./build.sh hello.rt hello && ./hello
set -euo pipefail
src="${1:?укажи .rt файл}"; name="${2:-$(basename "$src" .rt)}"
R="${RATTLE_HOME:-$(cd "$(dirname "$0")/../.." && pwd)/third_party/rattle/rattle}"
[ -x "$R/bin/rattle" ] || { echo "нет компилятора в $R — сначала ./scripts/fetch-rattle-via-codeload.sh" >&2; exit 1; }
libs="core=$R/lib/core.rti os=$R/lib/os.rti access=$R/lib/access.rti heap=$R/lib/heap.rti global=$R/lib/global.rti alloc=$R/lib/alloc.rti std=$R/lib/std.rti"
"$R/bin/rattle" build --unproved --crate-name "$name" --output "./$name" \
  --library-crates core,os,access,heap,global,alloc,std $libs "$name=$src,core,std"
