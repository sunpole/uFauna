# Сторонние компоненты и атрибуция

## Silero Models — синтез речи

- **Правообладатель:** Silero Team, https://github.com/snakers4/silero-models
- **Модель:** `v5_6_ru` (пакет `silero==0.5.5` в `tts-kit`), использованный голос — **`kseniya`** (№2 в tts-kit).
- **Лицензия:** Creative Commons Attribution-NonCommercial-ShareAlike 4.0 International (CC BY-NC-SA 4.0), текст лицензии: https://github.com/snakers4/silero-models/blob/master/LICENSE
- **Что сгенерировано:** все MP3 в `assets/audio/` — 544 файла карточек (408 ролей + 136 названий), 816 файлов вопросов в `assets/audio/quiz/`, 7 файлов откликов в `assets/audio/feedback/`.
- **Обязательная атрибуция для публичных материалов:**
  > Озвучка: Silero Models (snakers4/silero-models), голос kseniya, CC BY-NC-SA 4.0.
- **Ограничения:** некоммерческое использование; при коммерческом использовании аудио (продажа, платные продукты/игры/курсы, реклама) нужно получить отдельную коммерческую лицензию Silero (`hello@silero.ai`, Telegram `@silero_speech`) либо перегенерировать аудио на движке с подходящей лицензией. Веса моделей в репозиторий не входят; скрипты генерации прилагаются (`scripts/generate_audio.py`, `scripts/generate_quiz_audio.py`).
- **Производные аудиофайлы** распространяются на условиях CC BY-NC-SA 4.0 (см. `LICENSE`, раздел 2).

## Microsoft Fluent Emoji Flat — иконки ролевых карточек

- **Правообладатель:** Microsoft Corporation, https://github.com/microsoft/fluentui-emoji
- **Лицензия:** MIT License, https://github.com/microsoft/fluentui-emoji/blob/main/LICENSE
- **Что использовано:** 408 SVG-карточек `assets/cards/<id>-<role>.svg` (136 животных × самец/самка/детёныш) и HTML-превью `assets/cards/preview.html`. В карточки встроены иконки набора **Fluent Emoji Flat** (получены через Iconify API, https://icon-sets.iconify.design/fluent-emoji-flat/; локальный кэш `scripts/.icon_cache/fluent-emoji-flat/`). Состав и источник каждой роли зафиксированы в `data/images_manifest.json` / `export/images_manifest.json` и в `card_roles.image_source_url`.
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

## Программные зависимости

- **Node.js** (22.5+, встроенные `node:sqlite`, `node:http`) — MIT-подобная лицензия Node.js; сторонние npm-пакеты не используются.
- **Python 3** (стандартная библиотека: `sqlite3`, `json`, `csv`, `zipfile`, `wave`, `urllib`) — PSF License; для генерации аудио использовался `tts-kit` (`torch`, `silero`, `ffmpeg`) — их лицензии действуют отдельно; в комплект не входят.
- **ffmpeg** (только во время генерации MP3, в репозиторий не входит).
- **Шрифты:** системные шрифты (`Segoe UI`, `Trebuchet MS`, `Arial`); сторонние шрифты не заимствованы.
- **Иконки и изображения:** 408 SVG-карточек в `assets/cards/` на основе Microsoft Fluent Emoji Flat (MIT, см. раздел выше); других сторонних изображений нет.
