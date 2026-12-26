#!/usr/bin/env python3
"""Собирает docs/rattle/ECOSYSTEM.md и ecosystem.json из индекса safdafang/rattle-index.

Индекс (1849 записей) качается через GitHub API (blob) и не хранится в репозитории:
    python3 tools/build-ecosystem.py /tmp/rattle-index.json
"""
import json, sys, collections, datetime

src = sys.argv[1] if len(sys.argv) > 1 else "/tmp/rattle-index.json"
d = json.load(open(src))
E = d["entries"]
for e in E:
    e["stars"] = e.get("stars") or 0

KIND_RU = {"crate": "крейт", "app": "приложение", "tool": "инструмент", "editor": "редактор",
           "proof-lib": "proof-lib", "binding": "биндинг", "fork": "форк",
           "learning-resource": "обучение"}
CAT_RU = {
 "graphics-and-media": "Графика, 3D и медиа", "encoding-and-serialization": "Кодирование и сериализация",
 "math-and-science": "Математика и наука", "text-and-parsing": "Текст и парсинг",
 "crypto-and-security": "Крипто и безопасность", "networking": "Сеть",
 "compilers-and-vms": "Компиляторы и VM", "databases": "Базы данных",
 "os-and-system": "ОС и системное", "toolchains-and-builds": "Тулчейны и сборка",
 "agent-tooling": "Инструменты для агентов", "verification-and-auditing": "Верификация и аудит",
 "domain-specific": "Предметные области", "applications": "Приложения", "benchmarks": "Бенчмарки",
 "compression-and-archives": "Сжатие и архивы", "editor-support": "Поддержка редакторов",
 "interop": "Интероп", "formal-models": "Формальные модели", "proof-libraries": "Библиотеки доказательств",
 "testing": "Тестирование", "learning": "Обучение",
}

def verified(e):
    n = e.get("native") or {}
    return not n.get("foreign_shims") and not e.get("archived")

def table(entries, limit=40):
    out = ["| ★ | вид | проект | что это |", "|---:|---|---|---|"]
    for e in sorted(entries, key=lambda x: -x["stars"])[:limit]:
        name = e["name"].replace("|", "/")
        desc = (e["description"] or "").replace("|", "/")
        if len(desc) > 110: desc = desc[:107] + "…"
        url = e.get("repo") or e.get("url") or ""
        out.append(f"| {e['stars']} | {KIND_RU.get(e['kind'], e['kind'])} | [{name}]({url}) | {desc} |")
    return "\n".join(out)

def pick(*kw):
    res = []
    for e in E:
        blob = (e["name"] + " " + e["category"] + " " + " ".join(e.get("tags") or []) + " " + (e["description"] or "")).lower()
        if any(k in blob for k in kw):
            res.append(e)
    return res

lines = []
A = lines.append
A("# Экосистема Rattle: библиотеки, тулчейны, приложения\n")
A(f"> Собрано {datetime.date.today().isoformat()} из [safdafang/rattle-index]"
  "(https://github.com/safdafang/rattle-index) — независимого индекса сообщества "
  f"на **{len(E)}** проектов (снимок {d.get('generated_at','')[:10]}). Описания — "
  "пересказ авторов индекса; заявленное «доказано» никем не проверялось.\n")
A("Официального пакетного менеджера у Rattle нет: проект подключают, копируя его "
  "Bazel-правило или исходники. Крейты сообщества перечислены ниже.\n")

A("## Что есть по видам\n")
kinds = collections.Counter(e["kind"] for e in E)
A("| вид | сколько |\n|---|---:|")
for k, n in kinds.most_common():
    A(f"| {KIND_RU.get(k,k)} | {n} |")
A("")

A("## 3D, графика и медиа\n")
A(table(pick("3d", "glb", "gltf", "stl", "obj ", "cad", "mesh", "ray trac", "render", "shader", "sdf",
             "graphics", "image", "png", "svg", "video", "path trac", "photo", "pixel"), 30))
A("")
A("Практический вывод: **3D-модели на Rattle делать можно** — есть CAD-ядра "
  "(`cadrt`, `bob`, `rattleform`), 3D-тулкит `FangEngine`, экспорт в glTF/GLB/STL/OBJ "
  "и трассировщики с доказанными вычислениями.\n")

A("## Презентации, документы, графика для слайдов\n")
A(table(pick("presentation", "slide", "deck", "svg", "chart", "plot", "report", "document",
             "text", "font", "layout", "canvas", "draw"), 20))
A("")
A("Готового «pptx-крейта» в индексе нет. Но презентацию собирают из того, что есть: "
  "`png-rattle` (PNG), `andrewframes`/`zerochrome` (кадры и видео), `openchart`/`opentick` "
  "(графики), а SVG/HTML/PDF генерируются строками вообще без библиотек — "
  "см. пример `examples/rattle-slides`.\n")

A("## Готовые предсборки и тулчейны (чтобы не ждать 4–6 часов)\n")
A(table(pick("prebuilt", "prebuilt compiler", "docker", "toolchain", "package manager", "registry"), 15))
A("")
A("> [!WARNING]\n"
  "> Компилятор — часть доверенной базы Rattle. Предсборки от третьих лиц Anthropic "
  "не проверяло; для серьёзной работы собирайте `./bootstrap.sh` сами.\n")

A("## Сообщество и обучение\n")
A(table(pick("learning", "tutorial", "lessons", "course", "awesome", "book", "guide", "puzzles"), 15))
A("")

A("## По категориям\n")
bycat = collections.defaultdict(list)
for e in E:
    bycat[e["category"]].append(e)
for cat, items in sorted(bycat.items(), key=lambda kv: -len(kv[1]))[:12]:
    A(f"### {CAT_RU.get(cat, cat)} ({len(items)})\n")
    A(table(items, 8))
    A("")

A("## Как подключить библиотеку без пакетного менеджера\n")
A("""Rattle собирается Bazel'ом, но одиночный крейт можно подключить и голым
компилятором `rattle` — так сделано в этом репозитории:

```bash
# 1. скачать исходники крейта (любой способ, хоть git clone)
# 2. собрать свой бинарь сразу вместе с крейтом-зависимостью:
rattle build --unproved --crate-name app --output app \\
  --library-crates core,os,access,heap,global,alloc,std \\
  core=$LIB/core.rti ... std=$LIB/std.rti \\
  dsu=path/to/dsu/src/lib.rt,core,std \\
  app=src/main.rt,core,std,dsu
```

Работает: проверено на `PraxisGrove/rattle-dsu` (union-find) — пример
`examples/rattle-iuse`. В Bazel-проекте то же делается строкой
`rattle_library(name = "...", deps = ["@rattle//library/std"])`.\n""")

A("## Оговорки\n")
A("""* Индекс — не реестр: ничего не хостится, у каждого проекта свой автор и лицензия.
* «Доказано», «0 аксиом» — заявления авторов; статический скан индекса видит
  контракты и отсутствие аксиом, но не запускает прувер.
* Rattle — research preview без аудита: не для продакшена.
* Возраст экосистемы — дни, качество очень разное; смотрите на дату последнего коммита,
  лицензию и наличие `specs/` + `proofs/`.\n""")

open("docs/rattle/ECOSYSTEM.md", "w").write("\n".join(lines))

# курируемый machine-readable срез
keep = [e for e in E if e["stars"] >= 1 or verified(e)]
keep.sort(key=lambda e: -e["stars"])
out = {
  "source": "https://github.com/safdafang/rattle-index",
  "snapshot": d.get("generated_at"),
  "total_entries": len(E),
  "by_kind": dict(collections.Counter(e["kind"] for e in E)),
  "by_category": dict(collections.Counter(e["category"] for e in E)),
  "entries": [{k: e.get(k) for k in ("name","kind","category","repo","stars","license","description","tags","last_commit")} for e in keep],
}
json.dump(out, open("docs/rattle/ecosystem.json", "w"), ensure_ascii=False, indent=1)
print("ECOSYSTEM.md:", len("\n".join(lines)), "байт; ecosystem.json:", len(keep), "записей")
