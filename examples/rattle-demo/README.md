# Проекты на Rattle, собранные в этой песочнице

Компилятор: неофициальная сборка `oh-meh/rattle-unofficial-build` (upstream `anthropics/rattle@3237c14`,
Apache-2.0), переложенная через CI в ветку `rattle-binaries`.
Сборка программы: **12–21 мс**, все примеры собраны с `--unproved` (доказательства не проверялись).

| Файл | Что показывает |
|---|---|
| `hello.rt` | минимум: `println!` |
| `demo.rt` | `Vec`, итераторы, замыкания, срезы строк (UTF-8), `match` с guard, `while`, кастование |
| `ray.rt` | 3D-рендер без графических библиотек: трассировка лучей, структура с `#[derive(Drop)]`, `[f64; 3]`, запись PPM в stdout |

```bash
./build.sh hello.rt hello && ./hello
./build.sh demo.rt  demo  && ./demo
./build.sh ray.rt   ray   && ./ray > out.ppm      # P3 PPM, 480x320
```

Результат `ray.rt` лежит в [`../rattle-ray/rattle-ray.png`](../rattle-ray/rattle-ray.png).

## Чем это не является

`--unproved` означает, что не проверено **ничего**: ни память, ни арифметика, ни контракты.
Верифицированная сборка требует Bazel-монорепозитория, AnTT и ≥16 GiB RAM (и 4–6 часов на
bootstrap компилятора) — на 2 ядрах / 3 GiB это недоступно.
