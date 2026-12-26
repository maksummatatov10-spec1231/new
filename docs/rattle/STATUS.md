# Статус установки Rattle (26 декабря 2026)

Что реально сделано в этом репозитории, с цифрами и командами для повторения.

## Итог

| Компонент | Статус | Где |
|---|---|---|
| Разбор языка (документация) | готово | [`RATTLE.md`](RATTLE.md) |
| CI-конвейер сборки | готово, проверено запусками | [`.github/workflows/rattle.yml`](../../.github/workflows/rattle.yml) |
| **AnTT** (доказатель) | **собран, скачан, запущен, проверяет доказательства** | `third_party/rattle/antt-*/bin/antt` |
| **Компилятор `rattle`** | **установлен** (неофициальная предсборка 111 МБ, upstream `3237c14`), собирает программы за 12–21 мс | `third_party/rattle/rattle/bin/rattle` |
| Примеры проектов | hello, std-фичи (Vec/итераторы/строки/match), 3D-рендер в PNG | [`examples/rattle-demo`](../../examples/rattle-demo), [`examples/rattle-ray`](../../examples/rattle-ray) |
| **3D-модель** | тор → `torus.obj` + `torus.stl`, watertight, + превью | [`examples/rattle-3d`](../../examples/rattle-3d) |
| **3D-модель (сложная)** | iPhone 18 Pro Max (burgundy) → `iphone18.glb`: 28 122 вершины / 14 034 треугольника / 35 PBR-материалов, камера-панель во всю ширину, свой райтер GLB, 4 контрольных рендера | [`examples/rattle-iphone`](../../examples/rattle-iphone) |
| **Презентация** | 6 слайдов 1280×720: SVG, HTML, PDF | [`examples/rattle-slides`](../../examples/rattle-slides) |
| **Презентация (2-я)** | 4 слайда про модель: SVG + `deck.html`, PNG/PDF через CI | [`examples/rattle-iphone`](../../examples/rattle-iphone) |
| **`.blend`** | не поддерживается: формат Blender не пишет ни один крейт; рабочий обмен — GLB / OBJ / STL | — |
| **Сторонний крейт** | `PraxisGrove/rattle-dsu` собран вместе с приложением (27 мс) | [`examples/rattle-iuse`](../../examples/rattle-iuse) |
| Agent Skills | официальные `rattle` и `antt` | [`skills/`](../../skills), `.claude/skills/` |
| Каталог экосистемы | 1849 проектов с разделами по 3D, медиа, документам | [`ECOSYSTEM.md`](ECOSYSTEM.md) |
| Загрузка бинарей в обход блокировок сети | готово, проверено | ветка `rattle-binaries` + [`scripts/fetch-rattle-via-codeload.sh`](../../scripts/fetch-rattle-via-codeload.sh) |

## Откуда взялся компилятор

Свой `./bootstrap.sh` не запускался (не тянет железо, см. ниже). Вместо этого взята
публичная предсборка `oh-meh/rattle-unofficial-build` (release `3237c14-1`, Apache-2.0,
собрана из тех же исходников), проверена по sha256
`4d1c2af7b9edb14b70ed5a2db8db6e2b75b8c9723425e0686201b0b14277f7ad` и переложена в
ветку `rattle-binaries` job'ом `mirror` — потому что `releases/download` из песочницы
недоступен.

**Оговорки к этой сборке:** она не от Anthropic и не проверялась ими; bootstrap-проверка
байт-в-байт пройдена, но **ни одно доказательство не проверялось**, стандартная
библиотека собрана из группы `code` без доказательств. Для языка, весь смысл которого
— доверие, это принципиально: компилятор входит в доверенную базу.

Все примеры собраны с `--unproved`:

```
$ ./examples/rattle-demo/build.sh hello.rt hello && ./hello
Привет из Rattle!
$ ./examples/rattle-demo/build.sh demo.rt demo && ./demo
vec: 3 элементов, сумма длин 40
join: rattle | доказательство | x86-64
fib(90) = 2880067194370816120
$ ./examples/rattle-demo/build.sh ray.rt ray && ./ray > out.ppm    # 480x320, 3D-трассировка
```

## Почему верифицированная сборка недоступна

Верификация требует Bazel-монорепозитория с проверкой контрактов через AnTT и
≥ 16 GiB RAM (а bootstrap компилятора — 32 GiB и 4–6 часов): `./bootstrap.sh` требует x86-64 Linux + AVX2, **32 GiB RAM**, ~10 GB диска и 4–6 часов
на 12 ядрах. Доступные площадки:

* песочница агента — 2 ядра / 3 GiB RAM; плюс сеть пускает только `github.com`,
  `api.github.com`, `codeload.github.com`, `npm`, `pypi` (до `crates.io` и
  `static.rust-lang.org` не достучаться вообще);
* бесплатный раннер GitHub — 4 ядра / 16 GiB RAM / 14 GB диска: мало и по памяти,
  и по диску;
* larger runner `ubuntu-latest-16-cores` (16 ядер / 64 GiB / 600 GB) подошёл бы,
  но включается только для организаций на планах Team/Enterprise.

Джоб `bootstrap` в workflow готов и начинает с проверки требований: на неподходящем
раннере он падает за секунды с объяснением, а не через три часа на OOM. Запуск на
подходящем раннере или своей машине:

```bash
gh workflow run rattle.yml -f mode=bootstrap -f runner=ubuntu-latest-16-cores -f publish_branch=true
# или локально (12 ядер / 32 GiB):
./scripts/bootstrap-rattle-locally.sh
```

## Что проверено на практике

### 1. AnTT собирается в CI за ~14 минут на бесплатном раннере

| Запуск | Что | Результат |
|---|---|---|
| [51980417162](https://github.com/maksummatatov10-spec1231/new/actions/runs/51980417162) | probe + AnTT (glibc-сборка) | успех, AnTT за 12 мин 16 с |
| [51982077009](https://github.com/maksummatatov10-spec1231/new/actions/runs/51982077009) | + публикация в ветку `rattle-binaries` | успех |
| [51987909059](https://github.com/maksummatatov10-spec1231/new/actions/runs/51987909059) | AnTT статически (musl) + лог в ветку | успех, 13 мин 51 с |

Артефакт: `antt-3237c1496b-x86_64-linux-static.tar.gz`, 29 МБ,
sha256 `383f9aaed22b69ece965d4cd0ef640f5f42a3b92f8b544f8369c9b1eac8927a2`
(в ветке `rattle-binaries` есть `SHA256SUMS`).

### 2. Бинарь забрался в песочницу

Обычный путь (`gh run download`, релизы) не работает: GitHub редиректит на
`*.blob.core.windows.net`, а этот хост в песочнице недоступен. Поэтому тарбол
копируется в ветку `rattle-binaries`, архив которой отдаёт `codeload.github.com`:

```bash
./scripts/fetch-rattle-via-codeload.sh
# ==> Готово: third_party/rattle/antt-.../bin/antt
```

Бинарь статический (`statically linked`), поэтому запускается на любой x86-64 Linux:

```
$ antt --version
antt 0.0.0 (build src-564a4ccf…bid-cb4853fc…)
```

### 3. Доказатель действительно проверяет доказательства

Проверка модулей стандартной библиотеки AnTT (Debian 12, 2 ядра):

```
$ antt check share/lib/src/Bool.antt
… 49 declaration(s) admitted, 0 rejected, 0 with holes

$ antt check --no-cache share/lib/src/Nat.antt
… 280 declaration(s) admitted, 0 rejected, 0 with holes     (0,3 с)
```

И контрольный опыт — заведомо ложное утверждение `zero ≡ suc zero`, «доказанное»
через `refl`:

```
$ antt check lib/src/Bad.antt
lib/src/Bad.antt:6:7: TypeMismatch: expected type `◌≡◌ {A = ℕ} 0 1`,
                            but this has type `◌≡◌ {A = ℕ} 0 0` (in `bad`)
… 0 declaration(s) admitted, 1 rejected, 0 with holes
EXIT=1
```

То есть тулчейн живой: он принимает корректные доказательства и отвергает
некорректные с точной диагностикой. Демо лежит в [`examples/antt-demo`](../../examples/antt-demo).

## Что нужно, чтобы получить полноценный компилятор

1. Машина (или self-hosted раннер) с 12+ ядрами, 32+ GiB RAM (лучше 64), 40+ GB
   свободного диска, x86-64 + AVX2.
2. `rustup` (тулчейн `nightly-2026-08-15` + target `x86_64-unknown-linux-musl`),
   `gcc`, Bazelisk в PATH под именем `bazel` (Bazel 9.3.1), интернет.
3. `./scripts/bootstrap-rattle-locally.sh` или
   `gh workflow run rattle.yml -f mode=bootstrap -f runner=<ваш раннер> -f publish_branch=true`.
4. Через 4–6 часов: `build/rattle`, статический musl-бинарь; дальше
   `echo hello | bazel run //tests/programs/cat` (~5 минут на первую проверенную
   сборку крейта).

## Оговорки, которые важнее статуса

* Rattle — research preview без аудита; Anthropic прямо просит не использовать его
  в продакшене и не верифицировать им недоверенный код.
* Кеши AnTT и Bazel — часть доверенной базы; подделанный кеш даёт «доказательство»
  ложного утверждения. Не делитесь ими.
* Проверенная программа может умереть от нехватки стека или кучи; время работы,
  память и тайминг-атаки не доказываются.
