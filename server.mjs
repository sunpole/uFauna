#!/usr/bin/env node
// Сервер карточек «Животные: самец, самка, детёныш».
// Читает SQLite (data/animals.db), отдаёт API /api/cards, /api/cards/:id и статику из public/ и assets/.
import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import os from 'node:os';
import { fileURLToPath } from 'node:url';

const ROOT = path.dirname(fileURLToPath(import.meta.url));
const PUBLIC_DIR = path.join(ROOT, 'public');
const ASSETS_DIR = path.join(ROOT, 'assets');
const DB_PATH = path.join(ROOT, 'data', 'animals.db');
const EXPORT_JSON = path.join(ROOT, 'export', 'animals.json');
const PORT = Number(process.env.PORT || 4173);
const HOST = process.env.HOST || '0.0.0.0';

const MIME = {
  '.html': 'text/html; charset=utf-8',
  '.css': 'text/css; charset=utf-8',
  '.js': 'text/javascript; charset=utf-8',
  '.mjs': 'text/javascript; charset=utf-8',
  '.json': 'application/json; charset=utf-8',
  '.svg': 'image/svg+xml',
  '.png': 'image/png',
  '.jpg': 'image/jpeg',
  '.jpeg': 'image/jpeg',
  '.webp': 'image/webp',
  '.ico': 'image/x-icon',
  '.mp3': 'audio/mpeg',
  '.wav': 'audio/wav',
  '.txt': 'text/plain; charset=utf-8',
};

function readJson(file) {
  return JSON.parse(fs.readFileSync(file, 'utf-8'));
}

// Какую роль-«якорь» показывать картинкой в вопросе (это НЕ ответ, а тот, о ком спрашивают):
// «Кто мама/папа у телёнка?» → детёныш; «Кто самка у кролика?» → самец; «Кто самец у коровы?» → самка;
// «Как зовут детёныша коровы?» → самка; «... быка?» → самец.
const PROMPT_IMAGE_ROLE = {
  mom_of_young: 'young', dad_of_young: 'young',
  young_of_female: 'female', male_of_female: 'female',
  young_of_male: 'male', female_of_male: 'male',
};
function promptImageRoleFor(typeId) {
  return PROMPT_IMAGE_ROLE[typeId] || null;
}

function loadFromSqlite() {
  return import('node:sqlite').then(({ DatabaseSync }) => {
    const db = new DatabaseSync(DB_PATH, { readOnly: true });
    const metaRows = db.prepare('SELECT key, value FROM meta').all();
    const meta = Object.fromEntries(metaRows.map((r) => [r.key, r.value]));
    const categories = db.prepare('SELECT id, title FROM categories ORDER BY sort_order').all();
    const cardRows = db.prepare(`
      SELECT c.id, c.title, c.category_id, cat.title AS category_title, c.group_title, c.kind, c.title_audio, c.sort_order
      FROM cards c JOIN categories cat ON cat.id = c.category_id
      ORDER BY c.sort_order
    `).all();
    const roleRows = db.prepare(`
      SELECT card_id, role, role_title, word, stress, caption, audio_text, audio_file, audio_duration_sec, image_file, image_source_url
      FROM card_roles
    `).all();
    const aliasRows = db.prepare('SELECT card_id, role, word FROM card_aliases').all();
    const clips = db.prepare('SELECT card_id, role, audio_file, audio_duration_sec FROM card_roles').all();
    const qtypeRows = db.prepare('SELECT id, title, short_title, description, answer_role, age_hint, template, variants_json, sort_order FROM question_types ORDER BY sort_order').all();
    const qRows = db.prepare('SELECT id, type_id, prompt, prompt_variants_json, prompt_audio, card_id, difficulty, age_hint, answer_role, answer_word, answer_audio, answer_index, explanation, family_json, options_json FROM questions ORDER BY type_id, card_id').all();
    const qOptRows = db.prepare('SELECT question_id, option_index, word, role, audio_file, correct, source_card_id FROM question_options ORDER BY question_id, option_index').all();
    db.close();

    const rolesByCard = new Map();
    for (const r of roleRows) {
      if (!rolesByCard.has(r.card_id)) rolesByCard.set(r.card_id, []);
      rolesByCard.get(r.card_id).push(r);
    }
    const aliasesByCard = new Map();
    for (const a of aliasRows) {
      if (!aliasesByCard.has(a.card_id)) aliasesByCard.set(a.card_id, []);
      aliasesByCard.get(a.card_id).push({ role: a.role, word: a.word });
    }
    // Картинки ролей из card_roles: используются и в карточках, и в квизе (варианты + семья после ответа).
    const imageByRole = new Map();
    for (const r of roleRows) imageByRole.set(`${r.card_id}:${r.role}`, r.image_file || null);
    const roleImage = (cardId, role) => (cardId && role ? imageByRole.get(`${cardId}:${role}`) || null : null);
    // длительности клипов из audio_manifest.json (в SQLite лежит только роль; title длительность берём из манифеста)
    let manifest = {};
    try {
      manifest = readJson(path.join(ROOT, 'data', 'audio_manifest.json')).clips || {};
    } catch { manifest = {}; }

    const groups = {};
    const cards = cardRows.map((c) => {
      const roles = {};
      for (const rr of rolesByCard.get(c.id) || []) {
        roles[rr.role] = {
          role: rr.role,
          roleTitle: rr.role_title,
          word: rr.word,
          stress: rr.stress,
          caption: rr.caption,
          audioText: rr.audio_text,
          audio: rr.audio_file,
          audioDurationSec: rr.audio_duration_sec,
          image: rr.image_file || null,
          imageSourceUrl: rr.image_source_url || null,
        };
      }
      if (!groups[c.category_id]) groups[c.category_id] = [];
      if (!groups[c.category_id].includes(c.group_title)) groups[c.category_id].push(c.group_title);
      const tc = manifest[`${c.id}-title`];
      return {
        id: c.id,
        title: c.title,
        category: c.category_id,
        categoryTitle: c.category_title,
        group: c.group_title,
        kind: c.kind,
        titleAudio: c.title_audio,
        titleAudioDurationSec: tc?.durationSec ?? null,
        aliases: aliasesByCard.get(c.id) || [],
        roles,
      };
    });
    // ---------- quiz from SQLite ----------
    const optsByQ = new Map();
    for (const o of qOptRows) {
      if (!optsByQ.has(o.question_id)) optsByQ.set(o.question_id, []);
      optsByQ.get(o.question_id).push({
        word: o.word, role: o.role, audio: o.audio_file, correct: Boolean(o.correct), cardId: o.source_card_id,
        image: roleImage(o.source_card_id, o.role),
      });
    }
    let quizManifest = {};
    try { quizManifest = readJson(path.join(ROOT, 'data', 'quiz_audio_manifest.json')).clips || {}; } catch { quizManifest = {}; }
    let ageModes = [];
    try { ageModes = JSON.parse(meta.quiz_age_modes_json || '[]'); } catch { ageModes = []; }
    const quizTypeCounts = {};
    const typeMetaById = new Map(qtypeRows.map((t) => [t.id, t]));
    const quizQuestions = qRows.map((q) => {
      quizTypeCounts[q.type_id] = (quizTypeCounts[q.type_id] || 0) + 1;
      const options = optsByQ.get(q.id) || JSON.parse(q.options_json || '[]').map((o) => ({
        ...o, image: roleImage(o.cardId, o.role),
      }));
      const family = JSON.parse(q.family_json || '{}');
      family.images = {
        male: roleImage(q.card_id, 'male'),
        female: roleImage(q.card_id, 'female'),
        young: roleImage(q.card_id, 'young'),
      };
      const promptImageRole = promptImageRoleFor(q.type_id);
      return {
        id: q.id,
        type: q.type_id,
        typeTitle: typeMetaById.get(q.type_id)?.title || q.type_id,
        typeShortTitle: typeMetaById.get(q.type_id)?.short_title || '',
        prompt: q.prompt,
        promptVariants: JSON.parse(q.prompt_variants_json || '[]'),
        promptAudio: q.prompt_audio,
        promptAudioDurationSec: quizManifest[q.id]?.durationSec ?? null,
        promptImage: roleImage(q.card_id, promptImageRole),
        promptImageRole,
        cardId: q.card_id,
        difficulty: q.difficulty,
        ageHint: q.age_hint,
        answerRole: q.answer_role,
        answer: {
          word: q.answer_word, role: q.answer_role, roleTitle: { male: 'Самец', female: 'Самка', young: 'Детёныш' }[q.answer_role] || q.answer_role,
          audio: q.answer_audio, cardId: q.card_id, image: roleImage(q.card_id, q.answer_role),
        },
        options,
        answerIndex: q.answer_index,
        explanation: q.explanation,
        family,
      };
    });
    const quizTypes = qtypeRows.map((t) => ({
      id: t.id, shortTitle: t.short_title, title: t.title, description: t.description,
      answerRole: t.answer_role, ageHint: t.age_hint, template: t.template,
      variants: JSON.parse(t.variants_json || '[]'), count: quizTypeCounts[t.id] || 0,
    }));
    const qByDiff = { 1: 0, 2: 0, 3: 0 };
    for (const q of quizQuestions) qByDiff[q.difficulty] = (qByDiff[q.difficulty] || 0) + 1;
    const quiz = quizQuestions.length ? {
      meta: {
        schemaVersion: '1.0.0',
        questionCount: quizQuestions.length,
        typeCount: quizTypes.length,
        types: quizTypes,
        ageModes,
        counts: {
          byType: quizTypeCounts,
          byDifficulty: { 1: qByDiff[1], 2: qByDiff[2], 3: qByDiff[3] },
          byAgeMode: {
            malysh_4_5: qByDiff[1],
            znayka_6_7: qByDiff[1] + qByDiff[2],
            expert_8_10: quizQuestions.length,
          },
        },
        sourceOfTruth: 'sqlite:data/animals.db#questions',
      },
      questions: quizQuestions,
    } : loadQuizFromJson();

    const counts = {
      cards: cards.length,
      roles: roleRows.length,
      audioClips: Object.keys(manifest).length || roleRows.length + cards.length,
      aliases: aliasRows.length,
      questions: quiz?.questions?.length || 0,
      questionTypes: quiz?.meta?.typeCount || 0,
      quizAudioClips: quiz?.questions?.filter((q) => q.promptAudio).length || 0,
    };
    return {
      meta: {
        schemaVersion: meta.schema_version || '1.0.0',
        name: meta.name || 'Животные: самец, самка, детёныш',
        voice: meta.voice || 'xenia',
        voiceTitle: meta.audio_voice_title || null,
        audioPack: meta.audio_pack ? Number(meta.audio_pack) : null,
        audioPackId: meta.audio_pack_id || null,
        engine: meta.engine || 'silero v5.6',
        audioFormat: meta.audio_format || 'mp3 64kbps 44.1kHz mono',
        counts,
        contract: meta.each_row_has || '1 male + 1 female + 1 young',
        imagesIncluded: meta.images_included === 'true',
        generatedAtUtc: meta.generated_at_utc || null,
        sourceOfTruth: 'sqlite:data/animals.db',
      },
      categories,
      groups,
      cards,
      quiz,
    };
  });
}

function loadQuizFromJson() {
  try {
    const f = path.join(ROOT, 'export', 'questions.json');
    if (!fs.existsSync(f)) return null;
    const q = readJson(f);
    return { meta: { ...q.meta, sourceOfTruth: 'json:export/questions.json' }, questions: q.questions };
  } catch { return null; }
}

function loadFromJson() {
  const j = readJson(EXPORT_JSON);
  const cards = j.cards.map((c) => ({ ...c }));
  const quiz = loadQuizFromJson();
  // В questions.json картинок нет — обогащаем ответы/варианты/семью путями из animals.json.
  const cardById = new Map(cards.map((c) => [c.id, c]));
  const roleImage = (cardId, role) => cardById.get(cardId)?.roles?.[role]?.image || null;
  if (quiz?.questions) {
    for (const q of quiz.questions) {
      const answerRole = q.answerRole || q.answer?.role;
      const promptImageRole = q.promptImageRole || promptImageRoleFor(q.type);
      q.promptImageRole = promptImageRole;
      q.promptImage = q.promptImage || roleImage(q.cardId, promptImageRole);
      if (q.answer) q.answer.image = q.answer.image || roleImage(q.cardId, answerRole);
      if (Array.isArray(q.options)) {
        q.options = q.options.map((o) => ({ ...o, image: o.image || roleImage(o.cardId, o.role) }));
      }
      q.family = {
        ...(q.family || {}),
        images: {
          male: roleImage(q.cardId, 'male'),
          female: roleImage(q.cardId, 'female'),
          young: roleImage(q.cardId, 'young'),
        },
      };
    }
  }
  return {
    meta: { ...j.meta, counts: j.meta.counts || { cards: cards.length }, sourceOfTruth: 'json:export/animals.json' },
    categories: j.meta.categories || [],
    groups: j.meta.groups || {},
    cards,
    quiz,
  };
}

let DATA;
try {
  if (fs.existsSync(DB_PATH)) {
    DATA = await loadFromSqlite();
  } else {
    DATA = loadFromJson();
  }
} catch (err) {
  console.warn('SQLite недоступна, читаю export/animals.json:', err.message);
  DATA = loadFromJson();
}

const CARD_BY_ID = new Map(DATA.cards.map((c) => [c.id, c]));

function sendJson(res, status, obj) {
  const body = JSON.stringify(obj);
  res.writeHead(status, {
    'Content-Type': 'application/json; charset=utf-8',
    'Content-Length': Buffer.byteLength(body),
    'Access-Control-Allow-Origin': '*',
    'Cache-Control': 'no-store',
  });
  res.end(body);
}

function serveFile(res, filePath, { cache = false } = {}) {
  fs.stat(filePath, (err, st) => {
    if (err || !st.isFile()) {
      res.writeHead(404, { 'Content-Type': 'text/plain; charset=utf-8' });
      res.end('Не найдено');
      return;
    }
    const ext = path.extname(filePath).toLowerCase();
    const headers = {
      'Content-Type': MIME[ext] || 'application/octet-stream',
      'Content-Length': st.size,
      'Cache-Control': cache ? 'public, max-age=86400' : 'no-cache',
      'Accept-Ranges': 'bytes',
    };
    res.writeHead(200, headers);
    fs.createReadStream(filePath).pipe(res);
  });
}

const server = http.createServer((req, res) => {
  try {
    // Базовые защитные заголовки (uSecurity SEC-10/SEC-12). CSP не мешает встроенным стилям и data:-иконке.
    res.setHeader('X-Content-Type-Options', 'nosniff');
    res.setHeader('Referrer-Policy', 'no-referrer');
    res.setHeader('X-Frame-Options', 'DENY');
    res.setHeader('Content-Security-Policy', "default-src 'self'; img-src 'self' data:; media-src 'self'; style-src 'self' 'unsafe-inline'; script-src 'self'; connect-src 'self'; base-uri 'none'; frame-ancestors 'none'");
    const url = new URL(req.url, 'http://localhost');
    let pathname;
    try { pathname = decodeURIComponent(url.pathname); } catch { res.writeHead(400, { 'Content-Type': 'text/plain; charset=utf-8' }); res.end('Некорректный адрес'); return; }

    if (req.method === 'OPTIONS' && pathname.startsWith('/api/')) {
      res.writeHead(204, {
        'Access-Control-Allow-Origin': '*',
        'Access-Control-Allow-Methods': 'GET, OPTIONS',
        'Access-Control-Allow-Headers': 'Content-Type',
      });
      res.end();
      return;
    }

    if (pathname === '/api/health') {
      sendJson(res, 200, { ok: true, ...DATA.meta, cards: DATA.cards.length });
      return;
    }
    if (pathname === '/api/meta') {
      sendJson(res, 200, { meta: DATA.meta, categories: DATA.categories, groups: DATA.groups });
      return;
    }
    if (pathname === '/api/cards') {
      sendJson(res, 200, { meta: DATA.meta, categories: DATA.categories, groups: DATA.groups, cards: DATA.cards });
      return;
    }
    if (pathname === '/api/quiz' || pathname === '/api/quiz/questions') {
      if (!DATA.quiz) { sendJson(res, 404, { error: 'quiz_not_available' }); return; }
      sendJson(res, 200, DATA.quiz);
      return;
    }
    if (pathname === '/api/quiz/meta') {
      if (!DATA.quiz) { sendJson(res, 404, { error: 'quiz_not_available' }); return; }
      sendJson(res, 200, { meta: DATA.quiz.meta });
      return;
    }
    const qm = pathname.match(/^\/api\/quiz\/questions\/([a-z0-9_]+--[a-z0-9_]+)$/);
    if (qm) {
      const q = DATA.quiz?.questions?.find((x) => x.id === qm[1]);
      if (!q) sendJson(res, 404, { error: 'question_not_found', id: qm[1] });
      else sendJson(res, 200, { question: q });
      return;
    }
    const m = pathname.match(/^\/api\/cards\/([a-z0-9_]+)$/);
    if (m) {
      const card = CARD_BY_ID.get(m[1]);
      if (!card) sendJson(res, 404, { error: 'card_not_found', id: m[1] });
      else sendJson(res, 200, { card });
      return;
    }
    if (pathname.startsWith('/api/')) {
      sendJson(res, 404, { error: 'not_found' });
      return;
    }

    if (req.method !== 'GET' && req.method !== 'HEAD') {
      res.writeHead(405, { 'Content-Type': 'text/plain; charset=utf-8' });
      res.end('Метод не поддерживается');
      return;
    }

    // /assets/* — только из папки assets
    if (pathname.startsWith('/assets/')) {
      const target = path.resolve(ROOT, '.' + pathname);
      if (!target.startsWith(ASSETS_DIR + path.sep)) {
        res.writeHead(403); res.end(); return;
      }
      serveFile(res, target, { cache: true });
      return;
    }

    // статика из public/
    let rel = pathname === '/' ? '/index.html' : pathname;
    if (rel.endsWith('/')) rel += 'index.html';
    const target = path.resolve(PUBLIC_DIR, '.' + rel);
    if (!target.startsWith(PUBLIC_DIR + path.sep) && target !== PUBLIC_DIR) {
      res.writeHead(403); res.end(); return;
    }
    if (!fs.existsSync(target) || !fs.statSync(target).isFile()) {
      // SPA-фолбэк только для путей без расширения
      if (!path.extname(rel)) {
        serveFile(res, path.join(PUBLIC_DIR, 'index.html'));
      } else {
        res.writeHead(404, { 'Content-Type': 'text/plain; charset=utf-8' });
        res.end('Не найдено');
      }
      return;
    }
    serveFile(res, target, { cache: false });
  } catch (err) {
    console.error(err);
    res.writeHead(500, { 'Content-Type': 'text/plain; charset=utf-8' });
    res.end('Внутренняя ошибка сервера');
  }
});

function localUrls(port) {
  const urls = [`http://localhost:${port}`];
  for (const list of Object.values(os.networkInterfaces())) {
    for (const ni of list || []) {
      if (ni.family === 'IPv4' && !ni.internal) urls.push(`http://${ni.address}:${port}`);
    }
  }
  return urls;
}

server.on('error', (err) => {
  if (err.code === 'EADDRINUSE') {
    console.error(`Порт ${PORT} уже занят. Запусти с другим портом: $env:PORT=4180; node server.mjs`);
    process.exit(1);
  }
  throw err;
});

server.listen(PORT, HOST, () => {
  console.log('');
  console.log('  Карточки животных: самец, самка, детёныш');
  console.log(`  Карточек: ${DATA.cards.length}; источник данных: ${DATA.meta.sourceOfTruth}`);
  console.log('');
  for (const u of localUrls(PORT)) console.log('  ' + u);
  console.log('');
  console.log('  Остановить сервер: Ctrl+C');
  console.log('');
});
