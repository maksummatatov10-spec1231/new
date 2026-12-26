# Rattle: разбор языка + сборочный конвейер

Этот репозиторий — исследование нового языка программирования **Rattle** от Anthropic
(релиз 17 декабря 2026, Apache-2.0, research preview) и автоматизированная сборка его
тулчейна в GitHub Actions. Rattle — Rust-подобный язык, в котором каждая функция несёт
контракт `requires`/`ensures`, записанный на доказателе **AnTT**, и сборка не проходит,
пока все доказательства не сойдутся — вплоть до байтов машинного кода x86-64.

## Что здесь есть

| Путь | Что это |
|---|---|
| [`docs/rattle/RATTLE.md`](docs/rattle/RATTLE.md) | Полный разбор: что такое Rattle, как устроена верификация, AnTT, MIR и бэкенды, модель x86/Linux, синтаксис и контракты, демо и бенчмарки, ограничения, модель угроз, FAQ, ссылки |
| [`docs/rattle/STATUS.md`](docs/rattle/STATUS.md) | Что уже собрано и проверено на практике: логи запусков, sha256, результаты `antt check`, почему компилятор пока не собран |
| [`docs/rattle/INSTALL.md`](docs/rattle/INSTALL.md) | Как реально поставить: GitHub Actions, своя машина, macOS-порты, AnTT отдельно, траблшутинг, чек-лист |
| [`.github/workflows/rattle.yml`](.github/workflows/rattle.yml) | CI: `probe` (30 с), `antt` (сборка доказателя, бесплатный раннер), `bootstrap` (полная сборка компилятора, нужен larger runner), `smoke` |
| [`scripts/bootstrap-rattle-locally.sh`](scripts/bootstrap-rattle-locally.sh) | Локальная установка с проверкой требований (AVX2, 32 GiB RAM, 40 GB диска, bazel, rustup) |
| [`scripts/fetch-rattle-artifact.sh`](scripts/fetch-rattle-artifact.sh) | Скачать уже собранный `rattle`/`antt` из артефактов CI через `gh` |
| [`scripts/fetch-rattle-via-codeload.sh`](scripts/fetch-rattle-via-codeload.sh) | То же, но через `codeload.github.com` — работает в сетях, где артефакты и релизы заблокированы |
| [`docs/rattle/ECOSYSTEM.md`](docs/rattle/ECOSYSTEM.md) | Каталог экосистемы: **1849 проектов** (808 крейтов, 326 приложений, 291 инструмент), разделы «3D и медиа», «презентации и документы», предсборки, обучение; машинный срез — [`ecosystem.json`](docs/rattle/ecosystem.json) |
| [`skills/`](skills) | Официальные Agent Skills `rattle` и `antt` из `anthropics/rattle` (+ копия в `.claude/skills`) |
| [`examples/rattle-demo`](examples/rattle-demo) | Рабочие проекты на Rattle: hello, Vec/итераторы/строки/match, 3D-рендер; `build.sh` для сборки |
| [`examples/rattle-3d`](examples/rattle-3d) | **3D-модель**: тор → `torus.obj` + `torus.stl` (9216 треугольников, watertight) и превью |
| [`examples/rattle-iphone`](examples/rattle-iphone) | **3D-модель iPhone 18 Pro Max**: `iphone18.glb` (28 122 вершины, 14 034 треугольника, 35 PBR-материалов, burgundy, камера-панель во всю ширину) + 4 контрольных рендера + презентация из 4 слайдов |
| [`examples/rattle-slides`](examples/rattle-slides) | **Презентация**: генератор 6 слайдов 1280×720 (SVG + интерактивный `deck.html` + `deck.pdf`) |
| [`examples/rattle-iuse`](examples/rattle-iuse) | Свой бинарь + сторонний крейт из экосистемы (`PraxisGrove/rattle-dsu`) без Bazel |
| [`examples/rattle-ray`](examples/rattle-ray) | Трассировщик лучей на Rattle и отрендеренная картинка |
| [`examples/antt-demo`](examples/antt-demo) | Рабочее демо: AnTT отвергает ложное доказательство `zero ≡ suc zero` |

## Собрать и запустить программу на Rattle (проверено)

Компилятор уже в репозитории: `third_party/rattle/rattle/bin/rattle` (+ `lib/*.rti`),
неофициальная предсборка upstream `3237c14`, sha256 сверен.

```bash
cd examples/rattle-demo
./build.sh hello.rt hello && ./hello        # 12–21 мс на сборку
./build.sh demo.rt  demo  && ./demo         # Vec, итераторы, строки, match
./build.sh ray.rt   ray   && ./ray > out.ppm  # 3D-трассировка 480x320, P3 PPM
```

Доказатель AnTT лежит вне воркспейса (лимит снапшота): `~/rattle-toolchain/antt-*/bin/antt`.
Если папка `third_party/` не пережила снапшот — восстановление за секунды:

```bash
./scripts/fetch-rattle-via-codeload.sh
```

## Быстрый старт

```bash
# 1. проверка окружения и доступности исходников (~30 секунд)
gh workflow run rattle.yml -f mode=probe

# 2. собрать доказатель AnTT — это проходит на бесплатном раннере за ~30–60 минут
gh workflow run rattle.yml -f mode=antt

# 3. полная сборка компилятора (нужен раннер >= 16 ядер / 64 GiB RAM)
gh workflow run rattle.yml -f mode=bootstrap -f runner=ubuntu-latest-16-cores

# забрать результат
./scripts/fetch-rattle-artifact.sh          # rattle (артефакт CI)
./scripts/fetch-rattle-artifact.sh antt     # AnTT (артефакт CI)

# если артефакты/релизы заблокированы сетью — через ветку rattle-binaries
gh workflow run rattle.yml -f mode=antt -f publish_branch=true
./scripts/fetch-rattle-via-codeload.sh
```

Требования полной сборки: x86-64 Linux + AVX2, ≥ 32 GiB RAM, ~10 GB диска,
4–6 часов на 12 ядрах, `rustup` (тулчейн `nightly-2026-08-15`), `gcc`,
Bazelisk в PATH под именем `bazel`. Готовых бинарников Anthropic не публикует.

## Что уже сделано на Rattle

| Проект | Результат |
|---|---|
| 3D-модель | `torus.obj` / `torus.stl`: 4608 вершин, 9216 треугольников, watertight (13 824 ребра, каждое в 2 треугольниках) |
| 3D-рендер | `examples/rattle-ray/rattle-ray.png` — трассировка лучей, 480×320, 21 мс |
| 3D-модель | iPhone 18 Pro Max в GLB: 28 122 вершины, 14 034 треугольника, 35 материалов, 4 ракурса-скриншота — [`examples/rattle-iphone`](examples/rattle-iphone) |
| Презентация | 6 слайдов 1280×720: векторный SVG, интерактивный HTML, PDF — [`examples/rattle-slides/rendered`](examples/rattle-slides/rendered) |
| `.blend` | **не поддерживается**: Rattle пишет GLB/OBJ/STL, формат Blender не производит ни один крейт экосистемы |
| Сторонняя библиотека | `rattle-dsu` (union-find) собрана вместе со своим приложением за 27 мс |
| Доказательства | AnTT принимает 280 деклараций `Nat.antt` и отвергает ложное `zero ≡ suc zero` |

## Статус на 26.12.2026

* **AnTT собран в GitHub Actions и установлен** (статический musl-бинарь, 29 МБ):
  принимает корректные доказательства (`Nat.antt`: 280 деклараций) и отвергает
  ложные (`TypeMismatch`, exit 1). Подробности — [`docs/rattle/STATUS.md`](docs/rattle/STATUS.md).
* **Компилятор `rattle` установлен** (неофициальная предсборка `oh-meh/rattle-unofficial-build`,
  проверена по sha256, переложена в ветку `rattle-binaries`): программы собираются за
  12–21 мс. Примеры — [`examples/rattle-demo`](examples/rattle-demo) и
  [`examples/rattle-ray`](examples/rattle-ray) (3D-трассировка, 480×320).
* **Верификация (`bazel` + доказательства) недоступна**: нужен Bazel-монорепозиторий и
  ≥ 16 GiB RAM; bootstrap компилятора — 32 GiB и 4–6 часов. Workflow для этого готов.

## Что нужно помнить

* Rattle — **research preview**: не сопровождается, PR не принимаются, аудита
  безопасности не было, в продакшене и для недоверенного кода — нельзя.
* Только **x86-64 Linux** (musl, без glibc), одна архитектура, один процесс,
  нет пакетного менеджера.
* Проверенная программа всё ещё может упасть от нехватки стека или памяти;
  время работы, потребление памяти и тайминг-атаки не доказываются.
* Кеши AnTT и Bazel — часть доверенной базы: не делитесь ими с недоверенными людьми.

Лицензия кода Rattle — Apache-2.0, © 2026 Anthropic PBC. Материалы этого
репозитория — пересказ и обвязка для сборки.
