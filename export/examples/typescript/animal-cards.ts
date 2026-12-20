// Типы и помощники для интеграции uFauna (animal-cards) в TypeScript-проекты (web или Node 18+).
// Проверка типов: tsc --noEmit --strict --target ES2020 --module ESNext --lib ES2020,DOM animal-cards.ts

export type RoleId = 'male' | 'female' | 'young';
export type Difficulty = 1 | 2 | 3;

export interface RoleEntry {
  role: RoleId;
  roleTitle: string;
  word: string;
  stress: string;          // ударение знаком + перед ударной гласной: «льв+ица»
  caption: string;         // «Самка: львица»
  audioText: string;       // текст для синтеза: «С+амка: льв+ица.»
  audio: string;           // путь относительно корня комплекта: assets/audio/lev-female.mp3
  audioDurationSec: number | null;
  image: string | null;    // путь относительно корня комплекта: assets/cards/lev-female.svg (или null, если картинок нет)
  imageSourceUrl: string | null; // страница иконки-источника (Fluent Emoji Flat, MIT)
}

export interface Alias { role: RoleId; word: string; }

export interface AnimalCard {
  id: string;
  title: string;
  category: 'domestic' | 'wild' | 'birds' | 'water' | string;
  categoryTitle: string;
  group: string;
  kind: string;
  titleAudio: string;
  titleAudioDurationSec: number | null;
  aliases: Alias[];
  roles: Record<RoleId, RoleEntry>;
}

export interface AnimalsBank {
  meta: {
    schemaVersion: string;
    name: string;
    voice: string;
    engine: string;
    audioFormat: string;
    counts: Record<string, number>;
    quiz?: QuizMeta;
    [key: string]: unknown;
  };
  cards: AnimalCard[];
}

export interface QuizOption {
  word: string;
  role: RoleId;
  audio: string;
  correct: boolean;
  cardId: string;
}

export interface QuizQuestion {
  id: string;
  type: string;                 // mom_of_young | dad_of_young | young_of_female | young_of_male | male_of_female | female_of_male
  typeTitle: string;
  typeShortTitle: string;
  prompt: string;
  promptVariants: string[];
  promptAudio: string;
  promptAudioDurationSec?: number | null;
  cardId: string;
  cardTitle?: string;
  difficulty: Difficulty;
  ageHint: string;
  answerRole: RoleId;
  answer: { word: string; role: RoleId; roleTitle: string; audio: string; cardId: string };
  options: QuizOption[];        // всегда 4 варианта, ровно один correct
  answerIndex: number;
  explanation: string;
  family: Record<string, unknown>;
}

export interface QuizTypeInfo {
  id: string;
  shortTitle: string;
  title: string;
  description: string;
  answerRole: RoleId;
  ageHint: string;
  template: string;
  variants: string[];
  count: number;
}

export interface AgeMode {
  id: 'malysh' | 'znayka' | 'expert' | string;
  title: string;
  age: string;
  maxDifficulty: Difficulty;
  optionCount: 3 | 4;
  hint: string;
}

export interface QuizMeta {
  schemaVersion: string;
  questionCount: number;
  typeCount: number;
  types: QuizTypeInfo[];
  counts: { byType: Record<string, number>; byDifficulty: Record<string, number>; byAgeMode: Record<string, number> };
  ageModes: AgeMode[];
  defaultOptionCount?: number;
  easyOptionCount?: number;
}

export interface QuizBank { meta: QuizMeta; questions: QuizQuestion[]; }

/** База URL, где лежат animals.json, questions.json и папка assets/ (например, '/ufauna/' или './'). */
export interface FaunaSource {
  baseUrl: string;
  cards: AnimalCard[];
  quiz: QuizBank;
}

export async function loadFauna(baseUrl = './'): Promise<FaunaSource> {
  const base = baseUrl.endsWith('/') ? baseUrl : baseUrl + '/';
  const [animalsRes, quizRes] = await Promise.all([
    fetch(base + 'animals.json'),
    fetch(base + 'questions.json'),
  ]);
  if (!animalsRes.ok || !quizRes.ok) throw new Error(`Не удалось загрузить базу: animals=${animalsRes.status}, questions=${quizRes.status}`);
  const animals = (await animalsRes.json()) as AnimalsBank;
  const quiz = (await quizRes.json()) as { meta: QuizMeta; questions: QuizQuestion[] };
  return { baseUrl: base, cards: animals.cards, quiz: { meta: quiz.meta, questions: quiz.questions } };
}

/** Абсолютный URL файла (аудио или картинки) по относительному пути из базы. */
export function assetUrl(source: FaunaSource, relativePath: string): string {
  const loc = (globalThis as { location?: { href: string } }).location;
  return new URL(relativePath, new URL(source.baseUrl, loc?.href ?? 'http://localhost/')).href;
}

/** Абсолютный URL аудиофайла по относительному пути из базы. */
export function audioUrl(source: FaunaSource, relativePath: string): string {
  return assetUrl(source, relativePath);
}

/** Абсолютный URL картинки роли (если картинки в комплекте есть). */
export function imageUrl(source: FaunaSource, relativePath: string | null): string | null {
  return relativePath ? assetUrl(source, relativePath) : null;
}

/** Варианты для показа: в «Малыше» — правильный + 2 любых неправильных, в остальных режимах — все 4. */
export function optionsForMode(question: QuizQuestion, mode: AgeMode, rnd: () => number = Math.random): QuizOption[] {
  if (mode.optionCount >= 4 || question.options.length <= 3) return question.options.slice();
  const correct = question.options.find((o) => o.correct)!;
  const wrong = question.options.filter((o) => !o.correct).sort(() => rnd() - 0.5).slice(0, mode.optionCount - 1);
  return [correct, ...wrong].sort(() => rnd() - 0.5);
}

/** Проверка ответа: не доверяйте индексу из клиента, сверяйте флаг correct (для серверной логики). */
export function checkAnswer(question: QuizQuestion, optionIndex: number): { correct: boolean; correctIndex: number; explanation: string; answerAudio: string } {
  const chosen = question.options[optionIndex];
  return {
    correct: Boolean(chosen?.correct),
    correctIndex: question.options.findIndex((o) => o.correct),
    explanation: question.explanation,
    answerAudio: question.answer.audio,
  };
}

/** Вопросы, доступные для режима и выбранных групп. */
export function filterQuestions(quiz: QuizBank, mode: AgeMode, selectedTypeIds?: string[]): QuizQuestion[] {
  return quiz.questions.filter((q) => q.difficulty <= mode.maxDifficulty && (!selectedTypeIds || selectedTypeIds.includes(q.type)));
}
