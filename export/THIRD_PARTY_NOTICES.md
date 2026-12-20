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

## Программные зависимости

- **Node.js** (22.5+, встроенные `node:sqlite`, `node:http`) — MIT-подобная лицензия Node.js; сторонние npm-пакеты не используются.
- **Python 3** (стандартная библиотека: `sqlite3`, `json`, `csv`, `zipfile`, `wave`) — PSF License; для генерации аудио использовался `tts-kit` (`torch`, `silero`, `ffmpeg`) — их лицензии действуют отдельно; в комплект не входят.
- **ffmpeg** (только во время генерации MP3, в репозиторий не входит).
- **Шрифты и иконки:** системные шрифты (`Segoe UI`, `Trebuchet MS`, `Arial`) и встроенные SVG/эмодзи; сторонние шрифты и иконки не заимствованы.
- **Изображения:** отсутствуют (0 файлов); слоты `image_file` / `image_source_url` пустые.
