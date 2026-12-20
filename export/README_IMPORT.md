# uFauna (animal-cards) — база для импорта в любой проект

Готовый переносимый набор **с 408 SVG-картинками**: карточки «самец — самка — детёныш», детский банк вопросов и заранее сгенерированный звук голосом **Xenia** (Silero v5.6, `xenia`, **аудио-пак 2**). Версия комплекта — **2.1.0**. Подходит для веба, Python, C++, Java, JavaScript, TypeScript, C#, Unity, Godot и любых других проектов.

## Три способа передать базу в другой проект

1. **Архив или `git clone` (проще всего).** Скачайте `dist/uFauna-v2.1.0.zip` из корня репозитория https://github.com/sunpole/uFauna (или `git clone https://github.com/sunpole/uFauna.git`) и распакуйте в проект. В архиве уже лежат `export/`, `assets/audio/` (все 1367 MP3 аудио-пака 2, голос `xenia`) и `assets/cards/` (все 408 SVG-карточек + `preview.html`). Только звук отдельно — в архиве `dist/uFauna-audio-pack2-xenia.zip` (1367 MP3 + 3 манифеста + `README_AUDIO_PACK2.md`). Прошлый архив `dist/uFauna-v2.0.0.zip` — версия без картинок со старым аудио-паком 1 (`kseniya`).
2. **Нужный формат вручную.** Скопируйте из `export/` только JSON / CSV / SQLite (`animals.json`, `questions.json`, `animals.db` и т. п.), **отдельно** папку `assets/audio` и **отдельно** `assets/cards` из корня проекта: в `export/` аудио и картинки не дублируются, пути в базах относительные — `assets/audio/...`, `assets/cards/...`.
3. **HTTP API запущенного uFauna.** Запустите `node server.mjs` в корне проекта (порт 4173) и забирайте данные по `/api/cards`, `/api/quiz`, `/api/quiz/meta`, `/api/cards/:id`, `/api/health`; звук — по `http://localhost:4173/assets/audio/...`, картинки — по `http://localhost:4173/assets/cards/...`. У `/api/*` CORS `*`, поэтому веб-приложение с другого адреса/порта сможет обращаться. Для телефона в той же Wi‑Fi сети используйте LAN-адрес, который сервер печатает при запуске.

## Состав комплекта

```
animals.db              # SQLite-база (основной источник): карточки + вопросы + метаданные
animals.json            # карточки для веба/любых языков (JSON; image + imageSourceUrl у ролей)
questions.json          # 816 вопросов с вариантами, ответом, аудио и разбором (JSON)
questions.csv           # плоская таблица вопросов (разделитель ;)
quiz_templates.json     # 6 групп вопросов и словесные шаблоны для своей генерации
animals.csv             # плоская таблица карточек: 1 строка = 1 животное (23 колонки, включая пути к картинкам)
images_manifest.json    # манифест 408 картинок: файл, иконка (Fluent / авторская uFauna), URL источника, лицензия MIT
schema.sql              # DDL SQLite + комментарии
README_IMPORT.md        # этот файл
LICENSE, THIRD_PARTY_NOTICES.md  # лицензии и атрибуция (Silero, Fluent Emoji Flat, авторские иконки uFauna)
assets/audio/           # 544 MP3: 408 ролей + 136 названий карточек
assets/audio/quiz/      # 816 MP3: озвучка всех вопросов
assets/audio/feedback/  # 7 MP3: похвала/подсказки/финал для квиза
assets/cards/           # 408 SVG-карточек 256×256: <id>-male.svg, <id>-female.svg, <id>-young.svg + preview.html
examples/               # готовые примеры загрузки: Python, Node.js, Java, C#, TypeScript, C++, Web
```

## Что внутри и контракты

| Что | Количество | Контракт |
|---|---:|---|
| Карточки животных | 136 | 22 домашних, 44 диких зверя, 45 птиц, 25 водный мир |
| Ролевые ячейки | 408 | в каждой карточке ровно **1 самец (`male`) + 1 самка (`female`) + 1 детёныш (`young`)** |
| Аудио карточек | 544 | 408 подписей ролей + 136 названий; аудио-пак 2, голос `xenia`; MP3 64 кбит/с, 44,1 кГц, моно; 171 роль без дубля «самка: самка» |
| Группы вопросов | 6 | по 136 вопросов на группу |
| Вопросы квиза | 816 | в каждом ровно 4 варианта и ровно 1 правильный ответ; формулировки не повторяются |
| Аудио вопросов | 816 | полный текст каждого вопроса, MP3 64 кбит/с |
| Аудио откликов | 7 | похвала, подсказка, финал |
| Картинки ролей | 408 | 136 животных × 3 роли: SVG 256×256 в `assets/cards/`; у каждой роли заполнены `image_file` / `image` и `image_source_url` / `imageSourceUrl` |

### Картинки ролевых карточек (408 SVG)

- Файлы: `assets/cards/<id>-<role>.svg`, где `id` — id животного (`lev`, `korova`, …), `role` — `male`, `female` или `young`. Например: `assets/cards/lev-male.svg`, `assets/cards/lev-female.svg`, `assets/cards/lev-young.svg`.
- Формат: SVG 256×256 (вектор, масштабируется без потерь), в каждом файле есть `<title>` с подписью «Животное — роль: слово».
- Вид: животное **в полный рост, вид сбоку**, детские схематичные иллюстрации, без «мордочек»-эмодзи. Иконки: Microsoft Fluent Emoji Flat (MIT, 67 иконок) + 20 авторских SVG-иконок uFauna (MIT, `scripts/custom_icons.py` в репозитории) для видов, где Fluent даёт только «мордочку» или вид спереди: волк, лиса, медведь, белый медведь, лев, коала, панда, хомяк, морская свинка, лягушка, жаба, сова, филин, пингвин, енот, гиена, шакал, песец, морская звезда, морской конёк.
- Отличия ролей у всех 136 видов: **самец** — голубой фон, бейдж ♂, 100 % размера иконки; **самка** — розовый фон, бейдж ♀, 90 %; **детёныш** — жёлтый фон, бутылочка, 62 %.
- Размер иконки вида условно отражает рост (крупные птицы и звери больше, мелкие меньше); для похожих видов (певчие птицы, куньи, олени, тюлени и т. п.) применены различия оттенка/направления/растяжения. Это **не фотографии и не строгая биологическая реконструкция**; для научной точности замените SVG-файлы, сохранив имена и пути.
- Источник и лицензия: каждая карточка использует иконку Fluent Emoji Flat (`fluent-emoji-flat:<slug>`, `imageSourceUrl` → `https://icon-sets.iconify.design/fluent-emoji-flat/<slug>/`, MIT, © Microsoft Corporation) или авторскую иконку uFauna (`uFauna:custom-<slug>`, `imageSourceUrl` → `https://github.com/sunpole/uFauna/blob/main/scripts/custom_icons.py`, MIT, © Anton Mahomedov / sunpole); общий манифест — `images_manifest.json`; полные уведомления — в `THIRD_PARTY_NOTICES.md`.
- Как показывать в вебе: подставляйте базовый URL комплекта к относительному пути из `role.image` (или `image_file` в SQLite), например `new URL(card.roles.female.image, baseUrl).href`. В `examples/web/index.html` это уже сделано.
- Картинки в квизе: в основном приложении uFauna картинка показывается **в самом вопросе** (предмет вопроса, не ответ), у каждого варианта ответа и три картинки семьи (самец/самка/детёныш) — в разборе после ответа. В `questions.json` поля картинок не хранятся: картинку варианта можно получить по `option.cardId` + `option.role` → `assets/cards/<cardId>-<role>.svg` (так же для `answer.cardId` + `answer.role`), семью — по `family.cardId` + роли `male`/`female`/`young`, а картинку вопроса — по `cardId` и роли из таблицы:

  | Тип вопроса | О ком вопрос | Роль картинки вопроса |
  |---|---|---|
  | `mom_of_young`, `dad_of_young` | «Кто мама/папа у …?» | `young` (детёныш) |
  | `young_of_female`, `male_of_female` | «Как зовут детёныша …?», «Кто самец у …?» | `female` (самка) |
  | `young_of_male`, `female_of_male` | «Кто малыш у …?», «Кто самка у …?» | `male` (самец) |

  HTTP API `/api/quiz` уже отдаёт готовые поля `promptImage` + `promptImageRole`, `option.image`, `answer.image` и `family.images = { male, female, young }`.

### 6 групп вопросов

| id | Короткое название | Шаблон | Пример | Ответ |
|---|---|---|---|---|
| `mom_of_young` | Кто мама? | Кто мама у {детёныш_род}? | Кто мама у телёнка? | корова |
| `dad_of_young` | Кто папа? | Кто папа у {детёныш_род}? | Кто папа у телёнка? | бык |
| `young_of_female` | Малыш у мамы | Как зовут детёныша {самка_род}? | Как зовут детёныша коровы? | телёнок |
| `young_of_male` | Малыш у папы | Как зовут детёныша {самец_род}? / Кто малыш у {самец_род}? | Как зовут детёныша быка? | телёнок |
| `male_of_female` | Самец для самки | Кто самец у {самка_род}? | Кто самец у коровы? | бык |
| `female_of_male` | Самка для самца | Кто самка у {самец_род}? | Кто самка у быка? | корова |

У каждой группы есть второй вариант формулировки в `promptVariants`. В `quiz_templates.json` — исходные шаблоны с пояснением заполнителей (`youngGen`, `femaleAnchorGen`, `maleAnchorGen` и т. д.).

### Возрастные режимы (в `questions.json` → `meta.ageModes`)

| Режим | Возраст | Вариантов ответа | Вопросы | Доступно вопросов |
|---|---|---:|---|---:|
| `malysh` «Малыш» | 4–5 лет | 3 | только `difficulty = 1` (знакомые животные) | 174 |
| `znayka` «Знайка» | 6–7 лет | 4 | `difficulty ≤ 2` | 354 |
| `expert` «Эксперт» | 8–10 лет | 4 | все, включая редких животных и длинные названия | 816 |

Для режима «Малыш» UI берёт правильный ответ и 2 любых неправильных варианта из `options` (см. `optionsForMode` в TypeScript-примере). Вопросы выбираются случайно, без повторов; в одной игре — 10 вопросов.

### Особые случаи формулировок

- Общие названия детёнышей уточняются, чтобы вопрос был однозначным: «Кто мама у белого медвежонка?», «у поросёнка кабана», «у козлёнка косули», «у жеребёнка зебры», «у птенца ворона / вороны», «у малька сома / морского конька», «у личинки пчелы / краба / …», «у головастика лягушки / жабы».
- Для северного оленя в вопросах про самца используется «северного оленя» (а не «быка»), чтобы не было двух разных ответов на один вопрос «Кто самка у быка?».
- Если у самца и самки общее название (жираф, косуля, кит и т. п.), вопрос «Кто малыш у папы?» формулируется как «Кто малыш у жирафа?», а «у мамы» — «Как зовут детёныша жирафа?»; тексты вопросов не дублируются.

## Структура SQLite

- `meta(key, value)` — версия, количество карточек/ролей/вопросов/аудио, голос, движок, возрастные режимы, заметка о лицензии.
- `categories(id, title, sort_order)` — 4 категории.
- `cards(id, title, category_id, group_title, kind, title_audio, sort_order)`.
- `card_roles(card_id, role, role_title, word, stress, caption, audio_text, audio_file, audio_duration_sec, image_file, image_source_url)` — ровно 3 строки на карточку (`male`, `female`, `young`); `image_file` — путь `assets/cards/<id>-<role>.svg`, `image_source_url` — страница иконки-источника (Fluent Emoji Flat).
- `card_aliases(card_id, role, word)` — необязательные синонимы (например, `female: лисица`, `male: гусак`, `young: белёк`).
- `question_types(id, title, short_title, description, answer_role, age_hint, template, variants_json, sort_order)` — 6 групп.
- `questions(id, type_id, prompt, prompt_variants_json, prompt_audio, card_id, difficulty, age_hint, answer_role, answer_word, answer_audio, answer_index, explanation, family_json, options_json)`.
- `question_options(question_id, option_index, word, role, audio_file, correct, source_card_id)` — 4 варианта на вопрос, `correct = 1` ровно у одного.
- Представления: `v_cards_flat` (карточка × роль, включая `image_file` и `image_source_url`), `v_question_options` (вопрос × вариант).

Контрольные запросы:

```sql
-- 1. В каждой карточке ровно 3 роли; должно вернуться 0 строк
SELECT card_id, COUNT(*) AS cnt, COUNT(DISTINCT role) AS roles
FROM card_roles GROUP BY card_id HAVING cnt <> 3 OR roles <> 3;

-- 2. В каждом вопросе 4 варианта и ровно 1 правильный; должно вернуться 0 строк
SELECT question_id, COUNT(*) AS cnt, SUM(correct) AS correct_cnt
FROM question_options GROUP BY question_id HAVING cnt <> 4 OR correct_cnt <> 1;

-- 3. Все 6 групп вопросов
SELECT t.id, t.short_title, COUNT(q.id) AS questions
FROM question_types t JOIN questions q ON q.type_id = t.id
GROUP BY t.id ORDER BY t.sort_order;
```

## Как передать новые голоса (аудио-пак 2, `xenia`) в другие проекты, которые уже используют uFauna

Имена всех MP3 не изменились (`<id>-<role>.mp3`, `quiz/<question-id>.mp3`, `feedback/<id>.mp3`), поэтому код, который ссылается на те же пути, менять не нужно — заменяются только файлы и манифесты.

1. **Проект использует комплект uFauna (`export/` + `assets/audio/`):**
   - распакуйте `dist/uFauna-audio-pack2-xenia.zip` (1367 MP3 + `manifests/` + `README_AUDIO_PACK2.md`) или обновите репозиторий uFauna (`git pull`);
   - **полностью замените** старую папку `assets/audio/` (или её копию, например `public/fauna/audio/` в «Лётослове») на `assets/audio/` из пака 2 — не смешивайте файлы старого пака 1 (`kseniya`) и нового пака 2 (`xenia`);
   - замените манифесты `audio_manifest.json`, `quiz_audio_manifest.json`, `feedback_audio_manifest.json`; если проект использует БД/JSON/CSV — обновите их из `uFauna-v2.1.0.zip` (`export/animals.db`, `export/animals.json`, `export/animals.csv`): в 171 роли исправлены `caption`/`audioText` без дубля «Самка: самка …»;
   - если проект-получатель копирует файлы из uFauna импортёром (в «Лётослове» — `node scripts/import-fauna.mjs`), обновите uFauna и запустите импортёр заново;
   - проверьте: 544 + 816 + 7 = 1367 MP3, `voice: "xenia"`, `pack: 2`, в текстах нет «самка: самка».
2. **Проект ходит в uFauna по HTTP API:** обновите uFauna, перезапустите `node server.mjs`; пути `/assets/audio/...` те же, но отдаются новые файлы. `/api/health` → `voice: "xenia"`, `audioPack: 2`. В браузере сделайте `Ctrl+F5` или добавьте к аудио-URL `?pack=2` (в веб-интерфейсе uFauna уже добавлено для обхода старого кэша).
3. **Проект берёт только звук:** скопируйте `assets/audio/` и `manifests/` из архива в корень своего комплекта; пути в манифестах относительные — `assets/audio/...`.
4. **Атрибуция:** в проекте-получателе обновите уведомление — `Озвучка: Silero Models (snakers4/silero-models), голос xenia, CC BY-NC-SA 4.0` (некоммерческое использование с атрибуцией); полный текст — `THIRD_PARTY_NOTICES.md` из архива. Старый пак 1 (`kseniya`) остаётся в истории и `uFauna-v2.0.0.zip`.

## Как импортировать

### Вариант 1. Скопировать комплект целиком (проще всего)

Распакуй архив или скопируй папку `export` (вместе с `assets/audio` и `assets/cards`) в свой проект. Пути к аудио и картинкам в JSON/БД относительные: `assets/audio/...` и `assets/cards/...` от корня комплекта. Для веба отдавай `assets/audio` и `assets/cards` как статику и подставляй базовый URL:

```js
const audio = new Audio(baseUrl + '/' + question.promptAudio);
const wordAudio = new Audio(baseUrl + '/' + question.options[i].audio);
const roleImg = document.createElement('img');
roleImg.src = baseUrl + '/' + card.roles.female.image; // assets/cards/lev-female.svg
roleImg.alt = card.roles.female.caption;
```

### Вариант 2. Взять только JSON (веб, мобильные, C#, TS, Python, JS)

- `animals.json` → `cards`.
- `questions.json` → `{ meta, questions }`.
- Аудио — из `assets/audio`.

### Вариант 3. Взять только CSV (C++, Java, Excel, 1С и т. п.)

`animals.csv` и `questions.csv` — UTF-8 с BOM, разделитель `;`, одна строка = одна запись. В `animals.csv` 23 колонки: 20 прежних (`id … aliases`) и в конце `male_image`, `female_image`, `young_image` (пути `assets/cards/...svg`). В `questions.csv` колонки `option1…option4`, `answer_index` (0–3), `answer_word`, `prompt_audio`.

### Вариант 4. SQLite (Python, Node 22.5+, PHP, Go, Rust, Unity-плагины)

Скопируй `animals.db`; схема — в `schema.sql`.

### Вариант 5. HTTP API (если uFauna уже запущен)

```text
GET http://localhost:4173/api/cards          # все карточки (с image / imageSourceUrl у ролей)
GET http://localhost:4173/api/quiz           # все 816 вопросов (promptImage, image у options/answer, family.images)
GET http://localhost:4173/api/quiz/meta      # типы вопросов и возрастные режимы
GET http://localhost:4173/api/cards/lev      # одна карточка по id
GET http://localhost:4173/api/health         # проверка состояния и счётчики (imagesIncluded)
```

Звук и картинки:

```text
http://localhost:4173/assets/audio/quiz/mom_of_young--korova.mp3
http://localhost:4173/assets/audio/lev-male.mp3
http://localhost:4173/assets/cards/lev-male.svg
http://localhost:4173/assets/cards/lev-female.svg
http://localhost:4173/assets/cards/lev-young.svg
```

Пример для стороннего веб-приложения:

```js
const bank = await fetch('http://localhost:4173/api/quiz').then(r => r.json());
const q = bank.questions.find(x => x.id === 'mom_of_young--korova');
const audio = new Audio('http://localhost:4173/' + q.promptAudio);
audio.play();
const card = await fetch('http://localhost:4173/api/cards/lev').then(r => r.json());
const role = card.roles ? card.roles.female : card.card.roles.female;
const img = new Image();
img.src = 'http://localhost:4173/' + role.image; // assets/cards/lev-female.svg
```

Сервер должен быть запущен на ПК (или в сети); для доступа с другого устройства замените `localhost` на IP компьютера из строки, которую печатает `node server.mjs`.

### Примеры в `examples/`

| Язык / среда | Файл | Что делает | Проверка 20.12.2026 |
|---|---|---|---|
| Python 3 (stdlib) | `examples/load_cards.py`, `examples/load_quiz_and_cards.py` | SQLite → карточки + вопросы, проверки контрактов | PASS |
| Node.js 18+ | `examples/load_cards.mjs` (SQLite), `examples/load_quiz.mjs` (JSON + помощники) | чтение, проверки, `pickQuestions`, `checkAnswer` | PASS |
| Java 17+ | `examples/java/AnimalCards.java` | CSV → карточки + вопросы, проверка `answer_index` | PASS (javac 21.0.13.1) |
| C# / .NET 8+ | `examples/csharp/AnimalCards.csproj`, `Program.cs` | JSON (`System.Text.Json`) → карточки + вопросы, проверки | PASS (SDK 8.0.428) |
| TypeScript | `examples/typescript/animal-cards.ts` | типы, загрузчик, `optionsForMode`, `checkAnswer`, `filterQuestions` | PASS (`tsc --noEmit --strict`, tsc 7.0.2) |
| C++17 | `examples/cpp/animal_cards.cpp` | CSV → карточки + вопросы, проверки | UNKNOWN (компилятор C++ на ПК не найден; код без внешних зависимостей) |
| Web (standalone) | `examples/web/index.html` | мини-страница: карточка «Лев» + вопрос «Кто мама у телёнка?» с аудио | PASS (Chrome headless) |

Команды запуска примеров:

```powershell
# Python (из папки export)
python examples\load_quiz_and_cards.py

# Node.js
node examples\load_quiz.mjs
node examples\load_cards.mjs

# Java (класс компилируется в отдельную папку, чтобы не мусорить в export)
javac -encoding UTF-8 -d $env:TEMP\ufauna-java examples\java\AnimalCards.java
java "-Dfile.encoding=UTF-8" -cp $env:TEMP\ufauna-java AnimalCards .

# C# (сборка в Temp)
Copy-Item examples\csharp $env:TEMP\ufauna-cs -Recurse -Force
dotnet run --project $env:TEMP\ufauna-cs\AnimalCards.csproj -- (Get-Location).Path

# TypeScript
tsc --noEmit --strict --target ES2020 --module ESNext --lib "ES2020,DOM" examples\typescript\animal-cards.ts

# Web
python -m http.server 8000
# открыть http://localhost:8000/examples/web/
```

## Логика квиза (чтобы повторить в любом UI)

1. Загрузить `questions.json` (или таблицы `question_types`, `questions`, `question_options`).
2. Пользователь выбирает режим (`ageMode.id`) и группы (`types[].id`).
3. Отфильтровать вопросы: `difficulty <= mode.maxDifficulty`, `type` в выбранных группах; перемешать; взять 10 без повторов (желательно равномерно по группам).
4. Показать `prompt`, проиграть `promptAudio` (кнопка «Повторить вопрос»).
5. Показать варианты: для `optionCount = 3` — правильный + 2 случайных неправильных и перемешать; для 4 — все `options`.
6. У каждого варианта показать слово и отдельную кнопку звука (`option.audio`).
7. При выборе: сначала проиграть аудио выбранного варианта (`option.audio`), затем аудио-отклик; если ответ неверный — проиграть `answer.audio` (правильный ответ). Если ответ верный, правильный ответ второй раз не повторяется. Одновременно подсветить правильный/неправильный вариант (✓/✗) и показать `explanation`.
8. После 10 вопросов — результат: `correctCount / 10`, звёзды и кнопки «Ещё раз» / «Изменить настройки». Без таймера и без отрицательных оценок; при 0 правильных — поддерживающая формулировка.

## Звук и произношение

- Голос: **Xenia** (`xenia`, Silero v5.6, `v5_6_ru`, голос №1 в локальном `tts-kit`) — аудио-пак 2. Синтез через `tts-kit speak.synth_silero` со SSML `<prosody rate="...">` (как в «Лётослове»); старый аудио-пак 1 (`kseniya`, №2) остался в истории и `uFauna-v2.0.0.zip`.
- Ручные ударения: знак `+` перед ударной гласной (`л+ев`, `льв+ица`, `дет+ёныш`, `кор+ова`). Для ролей — из `data/lexicon.psv`/`lexicon.json`; для названий и 816 вопросов — из `data/ru_stress.json` (391 словоформа). Проверяется скриптами.
- Дополнительные гласные (`scripts/tts_ru.py`): в `ttsText` последняя гласная слова удваивается (`короваа`, `самкаа`, `телёнкаа`), а у слов на согласную/ь/й удваивается ударная гласная, кроме «ё» (`носор+оог`, `л+еев`); односложные слова (`кто`, `у`, `лев`, `бык`) не растягиваются. В манифестах: `text`/`prompt` — обычный текст, `spokenText` — с `+`, `ttsText` — с доп. гласными (подаётся в синтез), `ssml` — итоговая SSML-строка.
- Без дублей ролей: 171 роль, где слово уже начинается с «самка/самец/детёныш», озвучена и подписана без повтора роли — «Самка носорога.», «Самец акулы.», «Детёныш ламы.» (а не «Самка: самка носорога.»).
- Темпы SSML: роли — 88 %, названия — 92 %, вопросы — 88 %, отклики — 92 %; паузы 60/140 мс. Вопросы квиза озвучены полными фразами с вопросительной интонацией; варианты ответа и правильный ответ используют ролевые аудио с ручными ударениями.
- Формат: MP3 64 кбит/с, 44,1 кГц, моно. Исходные WAV (48 кГц, 16 бит) в комплект не входят; промежуточные WAV при генерации сохраняются во временной папке ОС (не удаляются скриптами).

## Лицензии и ограничения

- **Аудио:** Silero v5.6, голос `xenia` (аудио-пак 2; в старом паке 1 — `kseniya`) — некоммерческая лицензия с атрибуцией (CC BY-NC-SA 4.0). Публичный репозиторий с аудио допустим для некоммерческого использования с указанием авторства и лицензии; для коммерческого проекта аудио нужно перегенерировать на движке с подходящей лицензией (скрипты `generate_audio.py`, `generate_quiz_audio.py`, `tts_ru.py` прилагаются).
- **Картинки:** 408 SVG-карточек `assets/cards/` на основе **Microsoft Fluent Emoji Flat** — лицензия **MIT** (© Microsoft Corporation, https://github.com/microsoft/fluentui-emoji; 67 иконок) и **20 авторских SVG-иконок uFauna** — лицензия **MIT** (© Anton Mahomedov / sunpole, `scripts/custom_icons.py`; используются для видов, где Fluent даёт только «мордочку»/вид спереди). Уведомления и состав — в `THIRD_PARTY_NOTICES.md` и `images_manifest.json`. Иллюстрации схематичные (не фотографии); при замене картинок фиксируйте источник и лицензию каждого файла.
- **Тексты и код** — авторские материалы владельца; для публичного репозитория см. `LICENSE` в корне проекта.
- Грубые/бранные слова в базе отсутствуют; для собаки используются **пёс — собака — щенок**; проверка встроена в сборку.
