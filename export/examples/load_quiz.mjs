#!/usr/bin/env node
// Пример интеграции: карточки + вопросы квиза из JSON (Node.js 18+, без зависимостей).
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const BASE = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const AUDIO_BASE = fs.existsSync(path.join(BASE, 'assets', 'audio')) ? BASE : path.dirname(BASE);
const readJson = (name) => JSON.parse(fs.readFileSync(path.join(BASE, name), 'utf-8'));

export function loadAll() {
  const cardsBank = readJson('animals.json');
  const quizBank = readJson('questions.json');
  return { cards: cardsBank.cards, quiz: { meta: quizBank.meta, questions: quizBank.questions }, audioBase: AUDIO_BASE };
}

/** Подобрать вопросы под режим: malysh (4–5), znayka (6–7), expert (8–10). */
export function pickQuestions(quiz, modeId = 'malysh', selectedTypes = null, limit = 10) {
  const mode = quiz.meta.ageModes.find((m) => m.id === modeId);
  const pool = quiz.questions.filter((q) => q.difficulty <= (mode?.maxDifficulty ?? 3) && (!selectedTypes || selectedTypes.includes(q.type)));
  return pool.slice(0, limit);
}

/** Проверить ответ и вернуть разбор. */
export function checkAnswer(question, optionIndex) {
  const chosen = question.options[optionIndex];
  return {
    correct: Boolean(chosen?.correct),
    correctIndex: question.options.findIndex((o) => o.correct),
    correctWord: question.answer.word,
    explanation: question.explanation,
    audio: chosen?.audio ?? null,
  };
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const { cards, quiz, audioBase } = loadAll();
  if (cards.length !== 136) throw new Error('cards != 136');
  if (quiz.questions.length !== 816 || quiz.meta.typeCount !== 6) throw new Error('quiz != 816/6');
  for (const q of quiz.questions) {
    if (q.options.length !== 4 || q.options.filter((o) => o.correct).length !== 1) throw new Error('bad options ' + q.id);
    if (!fs.existsSync(path.join(audioBase, q.promptAudio))) throw new Error('missing audio ' + q.promptAudio);
  }
  const sample = quiz.questions.find((q) => q.id === 'young_of_female--korova');
  console.log(`OK: ${cards.length} карточек, ${quiz.questions.length} вопросов, 6 групп, аудио на месте`);
  console.log('Пример вопроса:', sample.prompt, '| ответ:', sample.answer.word, '| варианты:', sample.options.map((o) => o.word).join(', '));
  console.log('Режимы:', quiz.meta.ageModes.map((m) => `${m.title} (${m.age})`).join(' · '));
}
