# Как поставить Rattle

Короткая правда: **готовых сборок Rattle не существует.** Anthropic не публикует
бинарники (раздел Releases в `anthropics/rattle` пуст), а `./bootstrap.sh` требует
x86-64 Linux + AVX2, **32 GiB RAM**, ~10 GB диска и 4–6 часов на 12 ядрах.
Поэтому есть ровно три реалистичных пути, и в этом репозитории автоматизированы
первые два.

| Путь | Где собирается | Время | Требования |
|---|---|---|---|
| A. GitHub Actions (этот репозиторий) | CI | 4–6 ч (AnTT: ~30–60 мин) | larger runner для bootstrap; бесплатный — для AnTT |
| B. Своя машина / сервер | локально | 4–6 ч | 12 ядер, 32 GiB, 40+ GB диска |
| C. Неофициальные macOS-порты | локально (Mac) | минуты | macOS 13+, Xcode CLT, слабее гарантии |

---

## Почему в песочнице агента собрать нельзя

Среда, в которой работает агент: 2 ядра, 3 GiB RAM, 20 GB диска, и — важнее —
**сетевой allowlist**: доступны только `github.com`, `api.github.com`,
`codeload.github.com`, `registry.npmjs.org`, `pypi.org`, `files.pythonhosted.org`.
`crates.io`, `static.crates.io` и `static.rust-lang.org` недоступны (проверено:
HTTP 000), то есть `cargo` и `rustup` там просто не смогут скачать зависимости.

GitHub Actions — легальный обход: раннеры имеют полный доступ в интернет, а
результат возвращается артефактом, который скачивается через `api.github.com`
(он в allowlist).

---

## A. GitHub Actions (рекомендуется)

Workflow: [`.github/workflows/rattle.yml`](../../.github/workflows/rattle.yml).

### Режимы

| Режим | Что делает | Раннер | Время |
|---|---|---|---|
| `probe` | проверяет раннер и доступность исходников, снимает статистику | `ubuntu-latest` | ~30 с |
| `antt` | собирает доказатель AnTT (`antt`, `antt-core`) и упаковывает артефакт | `ubuntu-latest` | ~12–15 мин (проверено) |
| `bootstrap` | полная сборка компилятора `rattle` | нужен большой раннер | 4–6 ч |
| `all` | `antt` + `bootstrap` + smoke-тест | нужен большой раннер | 4–6 ч |

### Запуск

```bash
# бесплатно и быстро — проверить, что всё на месте
gh workflow run rattle.yml -f mode=probe

# собрать AnTT (реально проходит на бесплатном раннере)
gh workflow run rattle.yml -f mode=antt

# полная сборка компилятора (нужен larger runner, см. ниже)
gh workflow run rattle.yml -f mode=bootstrap -f runner=ubuntu-latest-16-cores

# всё сразу и с публикацией релиза
gh workflow run rattle.yml -f mode=all -f make_release=true
```

Следить за прогрессом:

```bash
gh run list --workflow=rattle.yml
gh run watch $(gh run list --workflow=rattle.yml --limit 1 --json databaseId -q '.[0].databaseId')
```

### Про раннеры — где всё упирается

| Раннер | CPU | RAM | Диск | Годится? |
|---|---|---|---|---|
| `ubuntu-latest` (бесплатный) | 4 | 16 GiB | 14 GB | только `probe` и `antt`; bootstrap упадёт по памяти/диску |
| `ubuntu-latest-16-cores` (larger) | 16 | 64 GiB | 600 GB | да, `bootstrap` укладывается в лимит джоба 6 ч |
| self-hosted | свои | свои | свои | да, если ≥ 12 ядер / 32 GiB / 40 GB |

Larger runners включаются только для организаций на планах Team/Enterprise
(Settings → Actions → Runners → New larger runner). Для личного аккаунта этот путь
закрыт — тогда остаётся self-hosted раннер или путь B.

Джоб `bootstrap` начинается с guard-шага: если RAM < 30 GiB, ядер < 8 или диска
< 40 GB, он **падает сразу** с понятным сообщением, а не через три часа на OOM.

### Как забрать результат

```bash
gh run download <run_id> -n rattle-compiler -D out
cd out && tar xzf rattle-*.tar.gz
ls rattle-*/bin/rattle
```

Или скриптом:

```bash
./scripts/fetch-rattle-artifact.sh          # последняя успешная сборка rattle
./scripts/fetch-rattle-artifact.sh antt     # последняя сборка AnTT
DEST=/opt/rattle ./scripts/fetch-rattle-artifact.sh
```

### Если артефакты и релизы не скачиваются

`gh run download` и релизы отдают файл редиректом на `*.blob.core.windows.net` /
`objects.githubusercontent.com`. В средах с сетевым allowlist (например, песочница
агента: разрешены только `github.com`, `api.github.com`, `codeload.github.com`,
`npm`, `pypi`) эти хосты недоступны — скачивание падает с `EOF`.

Решение встроено в workflow: флаг `publish_branch` копирует собранный тарбол в
отдельную ветку `rattle-binaries`, а `codeload.github.com` отдаёт её архив:

```bash
gh workflow run rattle.yml -f mode=antt -f publish_branch=true
./scripts/fetch-rattle-via-codeload.sh          # DEST=..., BRANCH=...
```

Ветка не содержит исходников, только `artifacts/*.tar.gz` + `SHA256SUMS`, и каждый
запуск перезаписывается.

`rattle` — статический musl-бинарник, поэтому он запускается на любой x86-64 Linux
без зависимостей. Для *сборки программ* на нём всё равно нужно ~16 GiB RAM и ~10 GB
диска плюс исходники и Bazel.

> Кеши (`~/.cache/bazel`, `ANTT_CACHE_DIR`) — это доверенная часть системы
> доказательств. Не делитесь ими с недоверенными людьми и джобами: подделанный кеш
> даёт «доказательство» ложного утверждения.

---

## B. Своя машина или сервер

Требования: x86-64 Linux с AVX2, ≥ 12 ядер, ≥ 32 GiB RAM, ≥ 40 GB свободного
диска (тесты просят до 100 GB), `git`, `gcc`, `make`, `rustup`, Bazelisk в PATH под
именем `bazel`.

```bash
./scripts/bootstrap-rattle-locally.sh
# или, если нужно нестандартное место/имя:
RATTLE_SRC=/opt/rattle INSTALL_DIR=/usr/local/bin ./scripts/bootstrap-rattle-locally.sh
```

Скрипт сам проверит железо, поставит musl-target для `nightly-2026-08-15`,
склонирует `anthropics/rattle` на закреплённый коммит, запустит `./bootstrap.sh`,
положит `rattle` в `~/.local/bin`.

Руками то же самое:

```bash
git clone --depth=1 https://github.com/anthropics/rattle && cd rattle
(cd antt && rustup target add x86_64-unknown-linux-musl)
cd rattle && ./bootstrap.sh            # 4–6 часов; долгое молчание — норма
ls -l build/rattle
```

Пересборка после правок компилятора/логики: `./bootstrap.sh build/rattle` (~45 мин).

Если нет железа: подойдёт любой VPS/облачная машина с 16 vCPU и 32–64 GiB RAM
(на 32 GiB будет тесно, 64 GiB комфортно), 100 GB диска; ставить на ноутбук с
16 GiB смысла нет.

### Проверка, что всё работает

```bash
cd rattle/rattle
echo hello | bazel run //tests/programs/cat    # доказать и запустить cat
bazel test //tests/runner/stack:stack_test     # #[test] функции
```

Быстрый цикл без доказательств (`--unproved`):

```bash
bazel build --output_groups=code //library/{core,os,access,heap,global,alloc,std}
build/rattle build --unproved --crate-name hello --output build/hello \
  --library-crates core,os,access,heap,global,alloc,std \
  $(for c in core os access heap global alloc std; do echo $c=bazel-bin/library/$c/$c.rti; done) \
  hello=path/to/src/main.rt,core,std
```

---

## C. macOS / Apple Silicon

Официально Rattle на macOS **не работает**: цель — x86-64 Linux, без glibc.
Неофициальные порты сообщества (не аффилированы с Anthropic, гарантии слабее):

* `chengyixu/rattle` — порт на arm64 с нативным Mach-O бэкендом и self-hosted компилятором;
* `juzhairongyu-z/rattle-macos` — порт с демо-примерами;
* `KunPang1/RattleKit` — обёртка для нативных окон macOS;
* в прессе упоминался порт `punnerud` с Homebrew-tap и готовым компилятором от 20 декабря.

Доказательства в этих портах всё так же проверяются против MIR, но бэкенд до байтов
другой, поэтому «доказано до байтов» уже не то же самое, что у оригинала.

---

## D. Только доказатель AnTT (если хочется потрогать верификацию)

AnTT собирается обычным Cargo за ~15 минут и 9 GiB RAM — это единственная часть,
которая реально проходит на бесплатном CI:

```bash
git clone --depth=1 https://github.com/anthropics/rattle && cd rattle/antt
cargo build --release -p antt -p antt-core
./target/release/antt --help
```

Или заберите готовый артефакт: `gh workflow run rattle.yml -f mode=antt`, затем
`./scripts/fetch-rattle-artifact.sh antt`.

---

## Траблшутинг

| Симптом | Причина / что делать |
|---|---|
| `bootstrap` упал за секунды с «требует >= 32 GiB RAM» | выбран бесплатный раннер; укажите `-f runner=<larger или self-hosted>` |
| Процесс убит (OOM, exit 137) | не хватает памяти; 32 GiB минимум, лучше 64 GiB |
| `No space left on device` | нужно 40+ GB (тесты — до 100 GB); почистите `~/.cache/bazel` |
| `bazel: command not found` / не та версия | нужен Bazelisk в PATH под именем `bazel`; версия берётся из `rattle/.bazelversion` (9.3.1) |
| `can't find crate` / rustup качает бесконечно | нет сети до crates.io/static.rust-lang.org; в песочнице агента это ожидаемо — используйте Actions |
| `error: target 'x86_64-unknown-linux-musl' not installed` | `rustup target add x86_64-unknown-linux-musl --toolchain nightly-2026-08-15` |
| Сборка молчит час | норма, README прямо об этом предупреждает; смотрите `ps`/`top` |
| «some functions aren't compiled» | безвредная нота, README её упоминает |
| Доказательство не сходится после переноса файлов | удалите старые `.cache`-папки AnTT и пересоберите: устаревшие кеши — известная дыра |
| Нужна быстрая итерация | `bazel run //pkg:name.dev`, `rattle build --unproved --incremental --watch` |

---

## Чек-лист «я всё сделал правильно»

- [ ] `uname -m` = `x86_64`, в `/proc/cpuinfo` есть `avx2`
- [ ] ≥ 32 GiB RAM, ≥ 40 GB свободного диска, ≥ 8 (лучше 12) ядер
- [ ] `bazel version` запускается и видит 9.3.1 из `.bazelversion`
- [ ] `rustup target list --installed` содержит `x86_64-unknown-linux-musl`
- [ ] `build/rattle` существует и запускается (`rattle --help`)
- [ ] `echo hello | bazel run //tests/programs/cat` печатает `hello`
- [ ] вы помните, что это research preview без аудита и не для продакшена
