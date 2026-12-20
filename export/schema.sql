-- Животные: самец, самка, детёныш. Схема v1.1 (текст + аудио + SVG-картинки ролей)
-- Совместимо с SQLite 3.35+ (JSON-функции не обязательны).
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS meta (
  key TEXT PRIMARY KEY,
  value TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS categories (
  id TEXT PRIMARY KEY,
  title TEXT NOT NULL,
  sort_order INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS cards (
  id TEXT PRIMARY KEY,
  title TEXT NOT NULL UNIQUE,
  category_id TEXT NOT NULL REFERENCES categories(id),
  group_title TEXT NOT NULL,
  kind TEXT NOT NULL DEFAULT 'mammal',
  title_audio TEXT,
  sort_order INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS card_roles (
  card_id TEXT NOT NULL REFERENCES cards(id) ON DELETE CASCADE,
  role TEXT NOT NULL CHECK (role IN ('male','female','young')),
  role_title TEXT NOT NULL,
  word TEXT NOT NULL,
  stress TEXT NOT NULL,
  caption TEXT NOT NULL,
  audio_text TEXT NOT NULL,
  audio_file TEXT NOT NULL,
  audio_duration_sec REAL,
  image_file TEXT DEFAULT NULL,        -- assets/cards/<card_id>-<role>.svg (относительно корня комплекта)
  image_source_url TEXT DEFAULT NULL,  -- страница иконки-источника (Fluent Emoji Flat, MIT)
  PRIMARY KEY (card_id, role)
);

CREATE TABLE IF NOT EXISTS card_aliases (
  card_id TEXT NOT NULL REFERENCES cards(id) ON DELETE CASCADE,
  role TEXT NOT NULL CHECK (role IN ('male','female','young')),
  word TEXT NOT NULL,
  PRIMARY KEY (card_id, role, word)
);

CREATE INDEX IF NOT EXISTS idx_cards_category ON cards(category_id, sort_order);
CREATE INDEX IF NOT EXISTS idx_roles_card ON card_roles(card_id);

-- ---------- Вопросы для детей (6 групп × 136 карточек = 816 вопросов) ----------
CREATE TABLE IF NOT EXISTS question_types (
  id TEXT PRIMARY KEY,
  title TEXT NOT NULL,
  short_title TEXT NOT NULL,
  description TEXT NOT NULL,
  answer_role TEXT NOT NULL CHECK (answer_role IN ('male','female','young')),
  age_hint TEXT NOT NULL,
  template TEXT NOT NULL,
  variants_json TEXT NOT NULL,
  sort_order INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS questions (
  id TEXT PRIMARY KEY,
  type_id TEXT NOT NULL REFERENCES question_types(id),
  prompt TEXT NOT NULL UNIQUE,
  prompt_variants_json TEXT NOT NULL,
  prompt_audio TEXT,
  card_id TEXT NOT NULL REFERENCES cards(id),
  difficulty INTEGER NOT NULL CHECK (difficulty BETWEEN 1 AND 3),
  age_hint TEXT NOT NULL,
  answer_role TEXT NOT NULL CHECK (answer_role IN ('male','female','young')),
  answer_word TEXT NOT NULL,
  answer_audio TEXT,
  answer_index INTEGER NOT NULL CHECK (answer_index BETWEEN 0 AND 3),
  explanation TEXT NOT NULL,
  family_json TEXT NOT NULL,
  options_json TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS question_options (
  question_id TEXT NOT NULL REFERENCES questions(id) ON DELETE CASCADE,
  option_index INTEGER NOT NULL CHECK (option_index BETWEEN 0 AND 3),
  word TEXT NOT NULL,
  role TEXT NOT NULL CHECK (role IN ('male','female','young')),
  audio_file TEXT,
  correct INTEGER NOT NULL CHECK (correct IN (0,1)),
  source_card_id TEXT,
  PRIMARY KEY (question_id, option_index)
);

CREATE INDEX IF NOT EXISTS idx_questions_type ON questions(type_id, card_id);
CREATE INDEX IF NOT EXISTS idx_questions_card ON questions(card_id);
CREATE INDEX IF NOT EXISTS idx_questions_difficulty ON questions(difficulty);

CREATE VIEW IF NOT EXISTS v_question_options AS
SELECT q.id AS question_id, q.type_id, q.prompt, q.difficulty, q.prompt_audio,
       qo.option_index, qo.word, qo.role, qo.audio_file, qo.correct, qo.source_card_id
FROM questions q JOIN question_options qo ON qo.question_id = q.id;

CREATE VIEW IF NOT EXISTS v_cards_flat AS
SELECT c.id AS card_id, c.title AS title, c.category_id AS category_id, cat.title AS category_title,
       c.group_title AS group_title, c.kind AS kind, c.title_audio AS title_audio,
       r.role AS role, r.role_title AS role_title, r.word AS word, r.stress AS stress,
       r.caption AS caption, r.audio_text AS audio_text, r.audio_file AS audio_file,
       r.audio_duration_sec AS audio_duration_sec, r.image_file AS image_file,
       r.image_source_url AS image_source_url
FROM cards c
JOIN categories cat ON cat.id = c.category_id
JOIN card_roles r ON r.card_id = c.id;

-- Контрольный запрос: в каждой карточке должно быть ровно 3 роли (male, female, young).
-- SELECT card_id, COUNT(*) AS roles, COUNT(DISTINCT role) AS distinct_roles
-- FROM card_roles GROUP BY card_id HAVING roles <> 3 OR distinct_roles <> 3;
