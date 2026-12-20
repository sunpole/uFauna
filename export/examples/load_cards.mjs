#!/usr/bin/env node
// Пример чтения базы animal-cards из SQLite (Node.js >= 22.5, встроенный node:sqlite).
import { DatabaseSync } from 'node:sqlite';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const BASE = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const AUDIO_BASE = fs.existsSync(path.join(BASE, 'assets', 'audio')) ? BASE : path.dirname(BASE);
const db = new DatabaseSync(path.join(BASE, 'animals.db'), { readOnly: true });

const cards = db.prepare(`
  SELECT c.id, c.title, c.category_id AS category, cat.title AS categoryTitle,
         c.group_title AS "group", c.kind, c.title_audio AS titleAudio
  FROM cards c JOIN categories cat ON cat.id = c.category_id
  ORDER BY c.sort_order
`).all();
const roles = db.prepare(`
  SELECT card_id AS cardId, role, role_title AS roleTitle, word, stress, caption, audio_text AS audioText,
         audio_file AS audio, audio_duration_sec AS audioDurationSec
  FROM card_roles
`).all();
db.close();

const byCard = new Map(cards.map((c) => [c.id, { ...c, roles: {} }]));
for (const r of roles) {
  const c = byCard.get(r.cardId);
  if (!c) continue;
  c.roles[r.role] = { ...r, image: null };
}
const out = [...byCard.values()];

let ok = out.length === 136;
for (const c of out) {
  const keys = Object.keys(c.roles).sort().join(',');
  if (keys !== 'female,male,young') { ok = false; console.error('BAD ROLES', c.id, keys); }
  for (const role of ['male', 'female', 'young']) {
    if (!fs.existsSync(path.join(AUDIO_BASE, c.roles[role].audio))) { ok = false; console.error('MISSING AUDIO', c.roles[role].audio); }
  }
}
if (!ok) process.exit(1);
console.log(`OK: ${out.length} карточек, ${out.length * 3} ролей, все аудиофайлы на месте`);
for (const id of ['lev', 'sobaka', 'sova', 'akula']) {
  const c = out.find((x) => x.id === id);
  console.log(c.title, '|', ['male', 'female', 'young'].map((r) => c.roles[r].caption).join(' · '));
}
if (process.argv.includes('--json')) console.log(JSON.stringify(out, null, 2));
