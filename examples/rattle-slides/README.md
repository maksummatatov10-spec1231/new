# Презентация, сгенерированная на Rattle

`deck.rt` пишет **6 слайдов 1280×720** в SVG и самодостаточный `deck.html`
(стрелки/пробел — листать, F — фуллскрин). Никаких библиотек: только строки и std.

```bash
../rattle-demo/build.sh deck.rt deck && ./deck
```

Файлы: `deck.html` (интерактивная дека), `slide1.svg` … `slide6.svg` (вектор, можно
открыть в браузере, Inkscape, Figma, Illustrator), `deck.pdf` — версия из CI
(рендер SVG через `rsvg-convert`, см. `.github/workflows/rattle.yml`, job `assets`).
