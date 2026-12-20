# Сторонние компоненты и атрибуция

## Silero Models — синтез речи

- **Правообладатель:** Silero Team, https://github.com/snakers4/silero-models
- **Модель:** `v5_6_ru` (пакет `silero==0.5.5` в `tts-kit`), использованный голос — **`xenia`** (голос №1 в tts-kit, аудио-пак 2). В предыдущем аудио-паке 1 использовался голос `kseniya` (№2).
- **Лицензия:** Creative Commons Attribution-NonCommercial-ShareAlike 4.0 International (CC BY-NC-SA 4.0), текст лицензии: https://github.com/snakers4/silero-models/blob/master/LICENSE
- **Что сгенерировано (аудио-пак 2, голос `xenia`):** все MP3 в `assets/audio/` — 544 файла карточек (408 ролей + 136 названий), 816 файлов вопросов в `assets/audio/quiz/`, 7 файлов откликов в `assets/audio/feedback/` (итого 1367 MP3; синтез через `tts-kit speak.synth_silero`, SSML, ручные ударения и доп. гласные — `scripts/tts_ru.py`). Отдельный архив звука — `dist/uFauna-audio-pack2-xenia.zip`.
- **Обязательная атрибуция для публичных материалов:**
  > Озвучка: Silero Models (snakers4/silero-models), голос xenia, CC BY-NC-SA 4.0.
- **Ограничения:** некоммерческое использование; при коммерческом использовании аудио (продажа, платные продукты/игры/курсы, реклама) нужно получить отдельную коммерческую лицензию Silero (`hello@silero.ai`, Telegram `@silero_speech`) либо перегенерировать аудио на движке с подходящей лицензией. Веса моделей в репозиторий не входят; скрипты генерации прилагаются (`scripts/generate_audio.py`, `scripts/generate_quiz_audio.py`, `scripts/tts_ru.py`).
- **Производные аудиофайлы** распространяются на условиях CC BY-NC-SA 4.0 (см. `LICENSE`, раздел 2).

## Microsoft Fluent Emoji Flat — иконки ролевых карточек

- **Правообладатель:** Microsoft Corporation, https://github.com/microsoft/fluentui-emoji
- **Лицензия:** MIT License, https://github.com/microsoft/fluentui-emoji/blob/main/LICENSE
- **Что использовано:** 408 SVG-карточек `assets/cards/<id>-<role>.svg` (136 животных × самец/самка/детёныш) и HTML-превью `assets/cards/preview.html`. В карточках для большинства видов используются **67 уникальных иконок Fluent Emoji Flat** (получены через Iconify API, https://icon-sets.iconify.design/fluent-emoji-flat/; локальный кэш `scripts/.icon_cache/fluent-emoji-flat/`). Для 20 видов, где Fluent Emoji Flat даёт только «мордочку» или вид спереди, используются авторские SVG-иконки uFauna (см. следующий раздел). Состав и источник каждой роли зафиксированы в `data/images_manifest.json` / `export/images_manifest.json` и в `card_roles.image_source_url`.
- **Переработка:** иконки встроены в карточки 256×256 с цветовым оформлением роли, бейджем (♂ / ♀ / бутылочка) и масштабом (самец 100 %, самка 90 %, детёныш 62 %); размер иконки вида условно отражает рост (крупные птицы и звери больше, мелкие меньше); для части видов применены CSS-фильтры оттенка/насыщенности, отражение и растяжение. Это **схематичные детские иллюстрации**, а не научные реконструкции и не фотографии; для строгой биологической точности замените файлы в `assets/cards/` на свои.
- **Текст уведомления MIT:**

```text
MIT License

Copyright (c) Microsoft Corporation.

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

## Авторские SVG-иконки uFauna (полный рост, вид сбоку)

- **Автор:** Anton Mahomedov (sunpole), проект uFauna — https://github.com/sunpole/uFauna
- **Лицензия:** MIT License (та же лицензия проекта, что и на код; текст — в `LICENSE`, раздел 1).
- **Где лежат:** `scripts/custom_icons.py` (исходник), встраиваются в карточки `assets/cards/*.svg` скриптом `scripts/generate_images.py`.
- **Зачем:** в наборе Fluent Emoji Flat часть животных существует только как «мордочка» или вид спереди (волк, лиса, медведь, белый медведь, лев, коала, панда, хомяк, морская свинка, лягушка, жаба, сова, филин, пингвин, енот, гиена, шакал, песец), а морская звезда и морской конёк отсутствуют. Для них нарисованы 20 авторских плоских SVG-иконок в полный рост (вид сбоку; для морской звезды — полный радиальный силуэт), в детском стиле, согласованном с оформлением карточек.
- **Список slug'ов:** `arctic-fox`, `bear`, `eagle-owl`, `fox`, `frog`, `guinea-pig`, `hamster`, `hyena`, `jackal`, `koala`, `lion`, `owl`, `panda`, `penguin`, `polar-bear`, `raccoon`, `seahorse`, `starfish`, `toad`, `wolf`.
- **Источник в манифесте:** `uFauna:custom-<slug>` и `imageSourceUrl` = https://github.com/sunpole/uFauna/blob/main/scripts/custom_icons.py. Внешние изображения для этих иконок не использовались.

## Программные зависимости

- **Node.js** (22.5+, встроенные `node:sqlite`, `node:http`) — MIT-подобная лицензия Node.js; сторонние npm-пакеты не используются.
- **Python 3** (стандартная библиотека: `sqlite3`, `json`, `csv`, `zipfile`, `wave`, `urllib`) — PSF License; для генерации аудио использовался `tts-kit` (`torch`, `silero`, `ffmpeg`) — их лицензии действуют отдельно; в комплект не входят.
- **ffmpeg** (только во время генерации MP3, в репозиторий не входит).
- **Шрифты:** системные шрифты (`Segoe UI`, `Trebuchet MS`, `Arial`); сторонние шрифты не заимствованы.
- **Иконки и изображения:** 408 SVG-карточек в `assets/cards/` на основе Microsoft Fluent Emoji Flat (MIT, 67 иконок) и авторских SVG-иконок uFauna (MIT, 20 иконок, `scripts/custom_icons.py`); других сторонних изображений нет.
