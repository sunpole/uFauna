/* Карточки «Животные: самец, самка, детёныш» — данные из /api/cards (SQLite), звук из assets/audio. */
(() => {
  'use strict';

  // Тёмные оттенки для активных вкладок с белым текстом (контраст ≥ 4.5:1, UD-05)
  const CAT_COLORS = {
    all: '#1F2A30',
    domestic: '#8C5E0F',
    wild: '#34704A',
    birds: '#2F6099',
    water: '#1F7585',
  };
  const FEEDBACK_BASE = 'assets/audio/feedback/';
  const ROLE_ORDER = ['male', 'female', 'young'];
  const BATCH = 24;

  const ICON_PLAY = '<svg class="icon-play" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M8.2 5.3c0-.9 1-1.5 1.8-1L18 11c.8.5.8 1.6 0 2.1l-8 6.7c-.8.5-1.8-.1-1.8-1V5.3Z"/></svg>';
  const ICON_SOUND = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 9.5v5h3.2l4.3 3.6V5.9L7.2 9.5H4Z" fill="currentColor" stroke="none"/><path d="M15 9a4.2 4.2 0 0 1 0 6"></path><path d="M17.8 6.5a7.8 7.8 0 0 1 0 11"></path></svg>';
  const ICON_PLAY_ALL = '<svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M7.5 5.5c0-.8.9-1.3 1.6-.9l8 6.5c.5.4.5 1.2 0 1.6l-8 6.5c-.7.5-1.6 0-1.6-.8V5.5Z"/></svg>';

  const state = {
    all: [],
    meta: null,
    categories: [],
    groups: {},
    category: 'all',
    group: '',
    query: '',
    limit: BATCH,
    shuffled: false,
    shuffleKeys: new Map(),
    quiz: null,          // { meta, questions }
    baseSubtitle: '',
  };

  const $ = (sel) => document.querySelector(sel);
  const els = {
    subtitle: $('#subtitle'),
    statCards: $('#statCards'),
    statRoles: $('#statRoles'),
    statQuestions: $('#statQuestions'),
    modeCards: $('#modeCards'),
    modeQuiz: $('#modeQuiz'),
    quizModeBadge: $('#quizModeBadge'),
    cardsView: $('#cardsView'),
    quizView: $('#quizView'),
    tabs: $('#categoryTabs'),
    search: $('#searchInput'),
    clearSearch: $('#clearSearch'),
    groupSelect: $('#groupSelect'),
    shuffleBtn: $('#shuffleBtn'),
    resultCount: $('#resultCount'),
    nowPlaying: $('#nowPlaying'),
    grid: $('#cardsGrid'),
    empty: $('#emptyState'),
    loadMore: $('#loadMoreBtn'),
  };

  // ---------------- audio controller ----------------
  const audioEl = new Audio();
  audioEl.preload = 'auto';
  let playToken = 0;
  let current = null; // { mode: 'role' | 'title' | 'card', cardId, role? }

  function assetUrl(rel) {
    const u = new URL(rel, document.baseURI);
    // Аудио-пак 2: одинаковые имена MP3, поэтому добавляем ?pack=2, чтобы браузер не взял старый кэш pack 1.
    if (u.pathname.endsWith('.mp3')) u.searchParams.set('pack', '2');
    return u.href;
  }

  function clearRoleHighlights() {
    els.grid.querySelectorAll('.role.is-playing, .title-play.is-playing').forEach((el) => el.classList.remove('is-playing'));
  }
  function clearAllHighlights() {
    els.grid.querySelectorAll('.card-all-btn.is-playing').forEach((el) => el.classList.remove('is-playing'));
  }
  function setNowPlaying(text, isError = false) {
    els.nowPlaying.textContent = text || '';
    els.nowPlaying.classList.toggle('is-error', Boolean(isError));
  }
  function stopPlayback() {
    playToken += 1;
    try { audioEl.pause(); audioEl.currentTime = 0; } catch (_) { /* noop */ }
    audioEl.onended = null;
    audioEl.onerror = null;
    current = null;
    clearRoleHighlights();
    clearAllHighlights();
    setNowPlaying('');
  }
  function playUrl(url, { onEnded, onError } = {}) {
    const token = ++playToken;
    audioEl.onended = () => {
      if (token !== playToken) return;
      if (onEnded) onEnded();
    };
    audioEl.onerror = () => {
      if (token !== playToken) return;
      if (onError) onError();
    };
    audioEl.src = url;
    try { audioEl.currentTime = 0; } catch (_) { /* noop */ }
    const promise = audioEl.play();
    if (promise && typeof promise.catch === 'function') {
      promise.catch((err) => {
        if (token !== playToken) return;
        if (err && err.name === 'AbortError') return;
        if (onError) onError(err);
      });
    }
  }
  function failAudio(cardId, role) {
    current = null;
    clearRoleHighlights();
    clearAllHighlights();
    setNowPlaying('Не удалось воспроизвести звук. Проверь, что файл на месте, и попробуй ещё раз.', true);
  }

  function playRole(card, role) {
    if (current && current.mode === 'role' && current.cardId === card.id && current.role === role) {
      stopPlayback();
      return;
    }
    stopPlayback();
    const data = card.roles[role];
    if (!data) return;
    current = { mode: 'role', cardId: card.id, role };
    const tile = els.grid.querySelector(`.role[data-card="${cssEscape(card.id)}"][data-role="${role}"]`);
    if (tile) tile.classList.add('is-playing');
    setNowPlaying(`Звучит: ${card.title} · ${data.roleTitle}: ${data.word}`);
    playUrl(assetUrl(data.audio), {
      onEnded: () => {
        current = null;
        clearRoleHighlights();
        setNowPlaying('');
      },
      onError: () => failAudio(card.id, role),
    });
  }

  function playTitle(card) {
    if (current && current.mode === 'title' && current.cardId === card.id) {
      stopPlayback();
      return;
    }
    stopPlayback();
    current = { mode: 'title', cardId: card.id };
    const btn = els.grid.querySelector(`.title-play[data-card="${cssEscape(card.id)}"]`);
    if (btn) btn.classList.add('is-playing');
    setNowPlaying(`Звучит: ${card.title}`);
    playUrl(assetUrl(card.titleAudio), {
      onEnded: () => {
        current = null;
        clearRoleHighlights();
        setNowPlaying('');
      },
      onError: () => failAudio(card.id, 'title'),
    });
  }

  function playCard(card) {
    if (current && current.mode === 'card' && current.cardId === card.id) {
      stopPlayback();
      return;
    }
    stopPlayback();
    const steps = [
      { role: 'title', audio: card.titleAudio, label: card.title },
      ...ROLE_ORDER.map((role) => {
        const r = card.roles[role];
        return { role, audio: r.audio, label: `${r.roleTitle}: ${r.word}` };
      }),
    ];
    current = { mode: 'card', cardId: card.id };
    const allBtn = els.grid.querySelector(`.card-all-btn[data-card="${cssEscape(card.id)}"]`);
    if (allBtn) allBtn.classList.add('is-playing');

    const runStep = (i) => {
      if (i >= steps.length) {
        current = null;
        clearRoleHighlights();
        clearAllHighlights();
        setNowPlaying('');
        return;
      }
      const step = steps[i];
      clearRoleHighlights();
      const selector = step.role === 'title'
        ? `.title-play[data-card="${cssEscape(card.id)}"]`
        : `.role[data-card="${cssEscape(card.id)}"][data-role="${step.role}"]`;
      const el = els.grid.querySelector(selector);
      if (el) el.classList.add('is-playing');
      current = { mode: 'card', cardId: card.id, role: step.role };
      setNowPlaying(i === 0 ? `Озвучиваем карточку: ${card.title}` : `Звучит: ${card.title} · ${step.label}`);
      playUrl(assetUrl(step.audio), {
        onEnded: () => {
          if (current && current.mode === 'card' && current.cardId === card.id) runStep(i + 1);
        },
        onError: () => failAudio(card.id, step.role),
      });
    };
    runStep(0);
  }

  // ---------------- helpers ----------------
  function norm(s) {
    return String(s || '').toLowerCase().replace(/ё/g, 'е').replace(/\s+/g, ' ').trim();
  }
  function esc(s) {
    return String(s == null ? '' : s)
      .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;').replace(/'/g, '&#39;');
  }
  function cssEscape(s) {
    if (window.CSS && typeof window.CSS.escape === 'function') return window.CSS.escape(s);
    return String(s).replace(/["\\]/g, '\\$&');
  }
  function plural(n, one, few, many) {
    const n10 = n % 10, n100 = n % 100;
    if (n10 === 1 && n100 !== 11) return one;
    if (n10 >= 2 && n10 <= 4 && (n100 < 12 || n100 > 14)) return few;
    return many;
  }

  // ---------------- filtering & rendering ----------------
  function countForCategory(catId) {
    if (catId === 'all') return state.all.length;
    return state.all.filter((c) => c.category === catId).length;
  }

  function buildTabs() {
    const cats = [{ id: 'all', title: 'Все' }, ...state.categories];
    els.tabs.innerHTML = '';
    for (const cat of cats) {
      const btn = document.createElement('button');
      btn.type = 'button';
      btn.className = 'tab' + (state.category === cat.id ? ' is-active' : '');
      btn.dataset.category = cat.id;
      btn.setAttribute('role', 'tab');
      btn.setAttribute('aria-selected', String(state.category === cat.id));
      btn.style.setProperty('--tab-color', CAT_COLORS[cat.id] || '#1F2A30');
      btn.innerHTML = `<span class="tab-dot"></span><span>${esc(cat.title)}</span><span class="tab-count">${countForCategory(cat.id)}</span>`;
      btn.addEventListener('click', () => {
        if (state.category === cat.id) return;
        state.category = cat.id;
        state.group = '';
        state.limit = BATCH;
        buildTabs();
        buildGroupOptions();
        render();
      });
      els.tabs.appendChild(btn);
    }
  }

  function buildGroupOptions() {
    let groups = [];
    if (state.category === 'all') {
      for (const cat of state.categories) {
        for (const g of (state.groups[cat.id] || [])) {
          if (!groups.includes(g)) groups.push(g);
        }
      }
    } else {
      groups = state.groups[state.category] || [];
    }
    if (state.group && !groups.includes(state.group)) state.group = '';
    els.groupSelect.innerHTML = '';
    const optAll = document.createElement('option');
    optAll.value = '';
    optAll.textContent = state.category === 'all' ? 'Все разделы' : 'Все подразделы';
    els.groupSelect.appendChild(optAll);
    for (const g of groups) {
      const opt = document.createElement('option');
      opt.value = g;
      opt.textContent = g;
      els.groupSelect.appendChild(opt);
    }
    els.groupSelect.value = state.group;
  }

  function getFiltered() {
    const q = norm(state.query);
    let list = state.all.filter((card) => {
      if (state.category !== 'all' && card.category !== state.category) return false;
      if (state.group && card.group !== state.group) return false;
      if (!q) return true;
      const parts = [card.title, card.categoryTitle, card.group];
      for (const role of ROLE_ORDER) {
        const r = card.roles[role];
        if (r) parts.push(r.word, r.roleTitle);
      }
      for (const a of card.aliases || []) parts.push(a.word);
      return norm(parts.join(' ')).includes(q);
    });
    if (state.shuffled) {
      list = list.slice().sort((a, b) => (state.shuffleKeys.get(a.id) ?? 0) - (state.shuffleKeys.get(b.id) ?? 0));
    }
    return list;
  }

  function roleHTML(card, role) {
    const r = card.roles[role];
    if (!r) return '';
    const art = r.image
      ? `<span class="role-art" aria-hidden="true"><img src="${esc(assetUrl(r.image))}" alt="" width="56" height="56" loading="lazy" decoding="async"></span>`
      : '';
    return `
      <button type="button" class="role role--${role}" data-card="${esc(card.id)}" data-role="${role}" data-action="role"
              aria-label="Озвучить: ${esc(r.roleTitle)}: ${esc(r.word)}. Нажми, чтобы услышать">
        ${art}
        <span class="role-text">
          <span class="role-label">${esc(r.roleTitle)}</span>
          <span class="role-word">${esc(r.word)}</span>
        </span>
        <span class="role-icon" aria-hidden="true">
          ${ICON_PLAY}
          <span class="bars"><span></span><span></span><span></span></span>
        </span>
      </button>`;
  }

  function cardHTML(card) {
    return `
      <article class="card" data-id="${esc(card.id)}" data-category="${esc(card.category)}">
        <header class="card-head">
          <div class="card-titles">
            <h2 class="card-title">${esc(card.title)}</h2>
            <p class="card-sub"><span class="cat-dot" aria-hidden="true"></span>${esc(card.categoryTitle)} · ${esc(card.group)}</p>
          </div>
          <div class="card-actions">
            <button type="button" class="icon-btn title-play" data-card="${esc(card.id)}" data-action="title"
                    aria-label="Произнести название: ${esc(card.title)}" title="Произнести название">
              ${ICON_SOUND}
            </button>
            <button type="button" class="card-all-btn" data-card="${esc(card.id)}" data-action="card"
                    aria-label="Озвучить всю карточку: ${esc(card.title)}" title="Озвучить всю карточку">
              ${ICON_PLAY_ALL}<span>Озвучить всё</span>
            </button>
          </div>
        </header>
        <div class="roles" role="group" aria-label="${esc(card.title)}: самец, самка, детёныш">
          ${roleHTML(card, 'male')}
          ${roleHTML(card, 'female')}
          ${roleHTML(card, 'young')}
        </div>
      </article>`;
  }

  function render() {
    stopPlayback();
    const list = getFiltered();
    const slice = list.slice(0, state.limit);
    els.grid.innerHTML = slice.map(cardHTML).join('');
    els.empty.hidden = list.length !== 0;
    els.loadMore.hidden = list.length <= state.limit;
    els.loadMore.textContent = `Показать ещё ${Math.min(BATCH, Math.max(0, list.length - state.limit))}`;
    if (list.length === 0) {
      els.resultCount.textContent = 'Ничего не найдено';
    } else if (list.length <= state.limit) {
      els.resultCount.textContent = `Карточек: ${list.length}`;
    } else {
      els.resultCount.textContent = `Показано ${slice.length} из ${list.length}`;
    }
  }

  // ---------------- data ----------------
  async function load() {
    try {
      const res = await fetch('/api/cards', { headers: { Accept: 'application/json' } });
      if (!res.ok) throw new Error('HTTP ' + res.status);
      const data = await res.json();
      state.all = data.cards || [];
      state.meta = data.meta || {};
      state.categories = data.categories || [];
      state.groups = data.groups || {};
      const counts = state.meta.counts || {};
      const nCards = counts.cards || state.all.length;
      const nRoles = counts.roles || state.all.length * 3;
      els.statCards.textContent = nCards;
      els.statRoles.textContent = nRoles;
      state.baseSubtitle = `${nCards} ${plural(nCards, 'карточка', 'карточки', 'карточек')} · ${nRoles} ${plural(nRoles, 'слово', 'слова', 'слов')} с озвучкой голосом Xenia · нажми на слово, чтобы услышать`;
      els.subtitle.textContent = state.baseSubtitle;
      document.title = `${nCards} ${plural(nCards, 'карточка', 'карточки', 'карточек')} · Животные: самец, самка, детёныш`;
      buildTabs();
      buildGroupOptions();
      render();
      // загружаем банк вопросов (если он есть в базе)
      try {
        const qres = await fetch('/api/quiz', { headers: { Accept: 'application/json' } });
        if (qres.ok) {
          const qdata = await qres.json();
          if (qdata && Array.isArray(qdata.questions) && qdata.questions.length) {
            state.quiz = qdata;
            const qCount = qdata.questions.length;
            if (els.statQuestions) els.statQuestions.textContent = qCount;
            if (els.quizModeBadge) els.quizModeBadge.textContent = qCount;
            initQuizUI();
            return;
          }
        }
        throw new Error('quiz unavailable');
      } catch (qerr) {
        console.warn('Quiz not loaded:', qerr);
        if (els.modeQuiz) {
          els.modeQuiz.disabled = true;
          els.modeQuiz.title = 'Банк вопросов не найден';
          els.quizModeBadge.textContent = '—';
        }
      }
    } catch (err) {
      console.error(err);
      els.grid.innerHTML = '';
      els.empty.hidden = false;
      els.empty.innerHTML = '<span class="empty-emoji" aria-hidden="true">⚠️</span>Не удалось загрузить базу карточек. Запусти сервер командой <b>node server.mjs</b> и обнови страницу.';
      els.resultCount.textContent = 'Ошибка загрузки';
    }
  }

  // ---------------- events ----------------
  els.grid.addEventListener('click', (event) => {
    const btn = event.target.closest('[data-action]');
    if (!btn) return;
    const action = btn.dataset.action;
    const cardId = btn.dataset.card;
    const card = state.all.find((c) => c.id === cardId);
    if (!card) return;
    if (action === 'role') playRole(card, btn.dataset.role);
    else if (action === 'title') playTitle(card);
    else if (action === 'card') playCard(card);
  });

  let searchTimer = 0;
  els.search.addEventListener('input', () => {
    state.query = els.search.value;
    els.clearSearch.hidden = state.query.length === 0;
    clearTimeout(searchTimer);
    searchTimer = setTimeout(() => {
      state.limit = BATCH;
      render();
    }, 90);
  });
  els.clearSearch.addEventListener('click', () => {
    els.search.value = '';
    state.query = '';
    els.clearSearch.hidden = true;
    state.limit = BATCH;
    render();
    els.search.focus();
  });
  els.groupSelect.addEventListener('change', () => {
    state.group = els.groupSelect.value;
    state.limit = BATCH;
    render();
  });
  els.shuffleBtn.addEventListener('click', () => {
    state.shuffled = !state.shuffled;
    if (state.shuffled) {
      state.shuffleKeys = new Map(state.all.map((c) => [c.id, Math.random()]));
    }
    els.shuffleBtn.classList.toggle('is-active', state.shuffled);
    els.shuffleBtn.querySelector('span').textContent = state.shuffled ? 'По порядку' : 'Перемешать';
    els.shuffleBtn.title = state.shuffled ? 'Вернуть обычный порядок' : 'Перемешать карточки';
    state.limit = BATCH;
    render();
  });
  els.loadMore.addEventListener('click', () => {
    state.limit += BATCH;
    render();
  });

  // =====================================================================
  //  QUIZ MODE
  // =====================================================================
  const qel = {
    start: $('#quizStart'), play: $('#quizPlay'), result: $('#quizResult'),
    ageModes: $('#ageModes'), types: $('#quizTypes'), typesAll: $('#quizTypesAll'),
    selectedTypesCount: $('#selectedTypesCount'), startBtn: $('#quizStartBtn'), startNote: $('#quizStartNote'),
    exitBtn: $('#quizExitBtn'), progressText: $('#quizProgressText'), progress: $('#quizProgress'), progressBar: $('#quizProgressBar'),
    score: $('#quizScore'), typeBadge: $('#quizTypeBadge'), cardHint: $('#quizCardHint'), prompt: $('#quizPrompt'),
    promptArt: $('#quizPromptArt'), promptImg: $('#quizPromptImg'),
    repeatBtn: $('#quizRepeatBtn'), audioStatus: $('#quizAudioStatus'), options: $('#quizOptions'), feedback: $('#quizFeedback'),
    resultEmoji: $('#resultEmoji'), resultTitle: $('#resultTitle'), resultText: $('#resultText'), resultStars: $('#resultStars'),
    againBtn: $('#quizAgainBtn'), settingsBtn: $('#quizSettingsBtn'), toCardsBtn: $('#quizToCardsBtn'),
  };
  const ROUND_LENGTH = 10;
  const FEEDBACK = {
    correct: ['correct-1.mp3', 'correct-2.mp3', 'correct-3.mp3'],
    wrong: ['wrong-1.mp3', 'wrong-2.mp3'],
    finishGood: 'finish-2.mp3',
    finishNeutral: 'finish-1.mp3',
  };
  const qz = {
    initialized: false,
    mode: 'malysh',
    modes: [],
    types: [],
    selectedTypes: new Set(),
    session: null,
  };
  const DEFAULT_MODES = [
    { id: 'malysh', title: 'Малыш', age: '4–5 лет', maxDifficulty: 1, optionCount: 3, hint: 'Простые вопросы и 3 варианта ответа.' },
    { id: 'znayka', title: 'Знайка', age: '6–7 лет', maxDifficulty: 2, optionCount: 4, hint: 'Вопросы посложнее и 4 варианта ответа.' },
    { id: 'expert', title: 'Эксперт', age: '8–10 лет', maxDifficulty: 3, optionCount: 4, hint: 'Все вопросы, включая редких животных.' },
  ];

  function shuffleArr(arr) {
    const a = arr.slice();
    for (let i = a.length - 1; i > 0; i -= 1) {
      const j = Math.floor(Math.random() * (i + 1));
      [a[i], a[j]] = [a[j], a[i]];
    }
    return a;
  }

  function setQuizAudioStatus(text) {
    if (qel.audioStatus) qel.audioStatus.textContent = text || '';
  }

  function currentMode() {
    return qz.modes.find((m) => m.id === qz.mode) || qz.modes[0] || DEFAULT_MODES[0];
  }

  function quizById(id) {
    return state.quiz?.questions?.find((q) => q.id === id) || null;
  }

  function initQuizUI() {
    if (!state.quiz) return;
    const meta = state.quiz.meta || {};
    qz.modes = Array.isArray(meta.ageModes) && meta.ageModes.length ? meta.ageModes : DEFAULT_MODES;
    qz.types = Array.isArray(meta.types) ? meta.types : [];
    qz.mode = qz.modes[0].id;
    qz.selectedTypes = new Set(qz.types.map((t) => t.id));
    qz.initialized = true;
    renderAgeModes();
    renderQuizTypes();
    updateQuizStartControls();
    showQuizPanel('start');
    bindQuizEvents();
    els.modeCards.addEventListener('click', () => setView('cards'));
    els.modeQuiz.addEventListener('click', () => setView('quiz'));
  }

  function renderAgeModes() {
    qel.ageModes.innerHTML = qz.modes.map((m) => `
      <button type="button" class="age-mode${m.id === qz.mode ? ' is-selected' : ''}" data-mode="${esc(m.id)}" aria-pressed="${m.id === qz.mode}">
        <span class="age-title"><span class="check-mark" aria-hidden="true">✓</span>${esc(m.title)} <span>· ${esc(m.age)}</span></span>
        <span class="age-desc">${esc(m.hint || '')}</span>
      </button>`).join('');
  }

  function renderQuizTypes() {
    qel.types.innerHTML = qz.types.map((t) => {
      const on = qz.selectedTypes.has(t.id);
      return `<button type="button" class="quiz-type${on ? ' is-selected' : ''}" data-type="${esc(t.id)}" aria-pressed="${on}" title="${esc(t.title)}">
        <span class="type-check" aria-hidden="true">✓</span><span>${esc(t.shortTitle || t.title)}</span><span class="type-count">${t.count || ''}</span>
      </button>`;
    }).join('');
  }

  function poolForCurrentSettings() {
    const mode = currentMode();
    return (state.quiz?.questions || []).filter((q) => q.difficulty <= mode.maxDifficulty && qz.selectedTypes.has(q.type));
  }

  function updateQuizStartControls() {
    const mode = currentMode();
    const avail = poolForCurrentSettings().length;
    const rounds = Math.min(ROUND_LENGTH, avail);
    qel.selectedTypesCount.textContent = `выбрано ${qz.selectedTypes.size} из ${qz.types.length} · доступно ${avail} ${plural(avail, 'вопрос', 'вопроса', 'вопросов')}`;
    qel.startBtn.disabled = qz.selectedTypes.size === 0 || avail === 0;
    qel.startNote.textContent = `${mode.hint || ''} В одной игре — ${rounds} ${plural(rounds, 'вопрос', 'вопроса', 'вопросов')}; повторов нет, ответы можно слушать.`;
  }

  function showQuizPanel(which) {
    qel.start.hidden = which !== 'start';
    qel.play.hidden = which !== 'play';
    qel.result.hidden = which !== 'result';
  }

  function bindQuizEvents() {
    qel.ageModes.addEventListener('click', (event) => {
      const btn = event.target.closest('[data-mode]');
      if (!btn) return;
      qz.mode = btn.dataset.mode;
      renderAgeModes();
      updateQuizStartControls();
    });

    qel.types.addEventListener('click', (event) => {
      const btn = event.target.closest('[data-type]');
      if (!btn) return;
      const id = btn.dataset.type;
      if (qz.selectedTypes.has(id)) qz.selectedTypes.delete(id);
      else qz.selectedTypes.add(id);
      renderQuizTypes();
      updateQuizStartControls();
    });

    qel.typesAll.addEventListener('click', () => {
      qz.selectedTypes = new Set(qz.types.map((t) => t.id));
      renderQuizTypes();
      updateQuizStartControls();
    });

    qel.startBtn.addEventListener('click', startQuiz);
    qel.againBtn.addEventListener('click', startQuiz);
    qel.settingsBtn.addEventListener('click', () => { stopPlayback(); setQuizAudioStatus(''); showQuizPanel('start'); updateQuizStartControls(); });
    qel.toCardsBtn.addEventListener('click', () => setView('cards'));
    qel.exitBtn.addEventListener('click', () => { stopPlayback(); setQuizAudioStatus(''); qz.session = null; showQuizPanel('start'); updateQuizStartControls(); });
    qel.repeatBtn.addEventListener('click', () => {
      const s = qz.session;
      if (s && qz.session === s) playQuestionAudio(s.questions[s.index]);
    });

    qel.options.addEventListener('click', (event) => {
      const soundBtn = event.target.closest('[data-sound]');
      if (soundBtn) {
        const s = qz.session;
        if (!s) return;
        const opt = s.currentOptions?.[Number(soundBtn.dataset.sound)];
        if (!opt) return;
        stopPlayback();
        setQuizAudioStatus(`Звучит: ${opt.word}`);
        soundBtn.classList.add('is-sound-playing');
        playUrl(assetUrl(opt.audio), {
          onEnded: () => { soundBtn.classList.remove('is-sound-playing'); if (qz.session === s) setQuizAudioStatus(''); },
          onError: () => { soundBtn.classList.remove('is-sound-playing'); if (qz.session === s) setQuizAudioStatus('Не удалось воспроизвести звук.'); },
        });
        return;
      }
      const optBtn = event.target.closest('[data-option]');
      if (optBtn) selectAnswer(Number(optBtn.dataset.option));
    });

    qel.feedback.addEventListener('click', (event) => {
      if (event.target.closest('#quizNextBtn')) nextQuestion();
    });
  }

  function setView(view) {
    if (view === 'quiz' && !state.quiz) return;
    stopPlayback();
    setQuizAudioStatus('');
    state.view = view;
    const isQuiz = view === 'quiz';
    els.cardsView.hidden = isQuiz;
    els.quizView.hidden = !isQuiz;
    els.modeCards.classList.toggle('is-active', !isQuiz);
    els.modeQuiz.classList.toggle('is-active', isQuiz);
    els.modeCards.setAttribute('aria-pressed', String(!isQuiz));
    els.modeQuiz.setAttribute('aria-pressed', String(isQuiz));
    if (isQuiz) {
      els.subtitle.textContent = `Игра-квиз: ${state.quiz.meta.questionCount} вопросов для детей 4–10 лет · голос Xenia · выбери возраст и темы`;
      if (qz.initialized) { qz.session = null; showQuizPanel('start'); updateQuizStartControls(); }
    } else {
      els.subtitle.textContent = state.baseSubtitle;
    }
    window.scrollTo(0, 0);
  }

  // Выбираем 10 вопросов с равномерным чередованием выбранных групп
  function pickSessionQuestions(mode) {
    const pool = poolForCurrentSettings();
    const byType = new Map();
    for (const q of pool) {
      const key = q.type;
      if (!byType.has(key)) byType.set(key, []);
      byType.get(key).push(q);
    }
    const queues = shuffleArr([...byType.values()].map((arr) => shuffleArr(arr)));
    const picked = [];
    let guard = 0;
    while (picked.length < Math.min(ROUND_LENGTH, pool.length) && guard < 1000) {
      let added = false;
      for (const queue of queues) {
        if (queue.length && picked.length < Math.min(ROUND_LENGTH, pool.length)) {
          picked.push(queue.pop());
          added = true;
        }
      }
      guard += 1;
      if (!added) break;
    }
    return shuffleArr(picked);
  }

  function startQuiz() {
    if (!state.quiz) return;
    const mode = currentMode();
    const questions = pickSessionQuestions(mode);
    if (!questions.length) return;
    stopPlayback();
    setQuizAudioStatus('');
    qz.session = {
      questions, index: 0, score: 0, correctCount: 0, answered: false, selectedIndex: null,
      modeId: mode.id, optionCount: mode.optionCount || 4, currentOptions: [],
    };
    showQuizPanel('play');
    renderQuestion();
  }

  function optionsForSession(q, s) {
    const all = q.options || [];
    if (s.optionCount >= 4 || all.length <= 3) {
      return all.map((o, idx) => ({ ...o, sourceIndex: idx }));
    }
    const correct = all.find((o) => o.correct);
    const wrong = shuffleArr(all.filter((o) => !o.correct)).slice(0, Math.max(0, s.optionCount - 1));
    return shuffleArr([correct, ...wrong]);
  }

  // Картинка-«якорь» в вопросе (тот, о ком спрашивают, а не ответ):
  // «Кто мама у телёнка?» → детёныш; «Кто самка у кролика?» → самец; «Кто самец у коровы?» → самка и т. д.
  const PROMPT_IMAGE_ROLES = {
    mom_of_young: 'young', dad_of_young: 'young',
    young_of_female: 'female', male_of_female: 'female',
    young_of_male: 'male', female_of_male: 'male',
  };

  function quizPromptImage(q) {
    if (!q) return null;
    const role = q.promptImageRole || PROMPT_IMAGE_ROLES[q.type] || '';
    const rel = q.promptImage || (role && q.cardId
      ? `assets/cards/${encodeURIComponent(q.cardId)}-${encodeURIComponent(role)}.svg`
      : '');
    if (!rel) return null;
    const word = (q.family && q.family[role]) || '';
    return { url: assetUrl(rel), alt: word ? `Картинка к вопросу: ${word}` : 'Картинка к вопросу' };
  }

  // Картинка роли для варианта ответа: из /api/quiz (image) или по cardId+role (фолбэк).
  function quizOptionImage(o) {
    if (!o) return '';
    const rel = o.image || (o.cardId && o.role
      ? `assets/cards/${encodeURIComponent(o.cardId)}-${encodeURIComponent(o.role)}.svg`
      : '');
    return rel ? assetUrl(rel) : '';
  }

  // Картинки семьи (самец, самка, детёныш) для разбора после ответа.
  function quizFamilyImages(q) {
    const fam = q.family || {};
    return ROLE_ORDER.map((role) => {
      const rel = fam.images?.[role]
        || (fam.cardId ? `assets/cards/${encodeURIComponent(fam.cardId)}-${encodeURIComponent(role)}.svg` : '');
      return rel ? assetUrl(rel) : '';
    }).filter(Boolean);
  }

  function renderQuestion() {
    const s = qz.session;
    if (!s) return;
    const q = s.questions[s.index];
    const total = s.questions.length;
    s.answered = false;
    s.selectedIndex = null;
    qel.feedback.hidden = true;
    qel.feedback.innerHTML = '';
    qel.feedback.className = 'quiz-feedback';
    qel.progressText.textContent = `Вопрос ${s.index + 1} из ${total}`;
    qel.progress.setAttribute('aria-valuemax', String(total));
    qel.progress.setAttribute('aria-valuenow', String(s.index));
    qel.progressBar.style.width = `${(s.index / total) * 100}%`;
    qel.score.textContent = String(s.score);
    qel.typeBadge.textContent = q.typeShortTitle || q.typeTitle || 'Вопрос';
    qel.cardHint.textContent = q.ageHint ? `возраст ${q.ageHint}` : '';
    qel.prompt.textContent = q.prompt;
    const promptArt = quizPromptImage(q);
    if (promptArt) {
      qel.promptImg.src = promptArt.url;
      qel.promptImg.alt = promptArt.alt;
      qel.promptArt.hidden = false;
    } else {
      qel.promptArt.hidden = true;
      qel.promptImg.removeAttribute('src');
      qel.promptImg.alt = '';
    }

    s.currentOptions = optionsForSession(q, s);
    qel.options.classList.toggle('is-three', s.currentOptions.length === 3);
    qel.options.innerHTML = s.currentOptions.map((o, idx) => {
      const img = quizOptionImage(o);
      return `
      <div class="quiz-option-row">
        <button type="button" class="quiz-option" data-option="${idx}">
          <span class="opt-mark" aria-hidden="true"></span>
          ${img ? `<span class="opt-art" aria-hidden="true"><img src="${esc(img)}" alt="" width="48" height="48" decoding="async"></span>` : ''}
          <span class="opt-word">${esc(o.word)}</span>
        </button>
        <button type="button" class="option-sound" data-sound="${idx}" aria-label="Прослушать вариант: ${esc(o.word)}" title="Прослушать слово">
          ${ICON_SOUND}
        </button>
      </div>`;
    }).join('');
    setQuizAudioStatus('');
    playQuestionAudio(q);
  }

  function playQuestionAudio(q) {
    const s = qz.session;
    if (!s) return;
    stopPlayback();
    setQuizAudioStatus('Звучит вопрос…');
    playUrl(assetUrl(q.promptAudio), {
      onEnded: () => { if (qz.session === s && s.questions[s.index] === q) setQuizAudioStatus(''); },
      onError: () => { if (qz.session === s && s.questions[s.index] === q) setQuizAudioStatus('Не удалось озвучить вопрос — нажми «Повторить вопрос».'); },
    });
  }

  function selectAnswer(optionIdx) {
    const s = qz.session;
    if (!s || s.answered) return;
    const q = s.questions[s.index];
    const opts = s.currentOptions;
    const chosen = opts[optionIdx];
    if (!chosen) return;
    s.answered = true;
    s.selectedIndex = optionIdx;
    stopPlayback();
    const correctIndex = opts.findIndex((o) => o.correct);
    const correctOpt = opts[correctIndex];
    const rowButtons = [...qel.options.querySelectorAll('.quiz-option')];
    rowButtons.forEach((btn, idx) => {
      btn.disabled = true;
      const mark = btn.querySelector('.opt-mark');
      if (opts[idx].correct) {
        btn.classList.add('is-correct');
        if (mark) mark.textContent = '✓';
      } else if (idx === optionIdx) {
        btn.classList.add('is-wrong');
        if (mark) mark.textContent = '✗';
      }
    });
    qel.options.querySelectorAll('.option-sound').forEach((b) => { b.disabled = true; });

    const isCorrect = Boolean(chosen.correct);
    if (isCorrect) {
      s.score += 1;
      s.correctCount += 1;
    }
    qel.score.textContent = String(s.score);
    const total = s.questions.length;
    qel.progress.setAttribute('aria-valuenow', String(s.index + 1));
    qel.progressBar.style.width = `${((s.index + 1) / total) * 100}%`;

    const last = s.index === total - 1;
    const emoji = isCorrect ? ['🎉', '🌟', '👏'][Math.floor(Math.random() * 3)] : '🙂';
    const title = isCorrect ? ['Верно!', 'Молодец!', 'Точно!'][Math.floor(Math.random() * 3)] : `Правильный ответ: ${correctOpt.word}`;
    const familyUrls = quizFamilyImages(q);
    const familyHtml = familyUrls.length
      ? `<div class="feedback-family" aria-hidden="true">${familyUrls.map((url) => `<img src="${esc(url)}" alt="" width="40" height="40" loading="lazy" decoding="async">`).join('')}</div>`
      : '';
    qel.feedback.className = 'quiz-feedback' + (isCorrect ? '' : ' is-wrong');
    qel.feedback.innerHTML = `
      <div class="feedback-main">
        <span class="feedback-emoji" aria-hidden="true">${emoji}</span>
        <div class="feedback-text">
          <strong class="feedback-title">${esc(title)}</strong>
          ${familyHtml}
          <p class="feedback-explanation">${esc(q.explanation)}</p>
        </div>
      </div>
      <button type="button" id="quizNextBtn" class="btn btn-primary">${last ? 'Показать результат' : 'Дальше →'}</button>`;
    qel.feedback.hidden = false;

    // Озвучка ответа: выбранный ответ → отклик (похвала/подсказка) → если ответ неверный, правильный ответ.
    const pool = isCorrect ? FEEDBACK.correct : FEEDBACK.wrong;
    const clip = FEEDBACK_BASE + pool[Math.floor(Math.random() * pool.length)];
    playAnswerSequence(chosen.audio, clip, isCorrect ? null : correctOpt.audio, chosen.word, correctOpt.word);

    const nextBtn = qel.feedback.querySelector('#quizNextBtn');
    if (nextBtn) nextBtn.focus({ preventScroll: true });
  }

  function playAnswerSequence(chosenRel, clipRel, correctRel, chosenWord, correctWord) {
    const s = qz.session;
    const finish = () => { if (qz.session === s) setQuizAudioStatus(''); };
    const afterFeedback = () => {
      if (qz.session !== s) return;
      if (!correctRel) { finish(); return; }
      setQuizAudioStatus(`Правильный ответ: ${correctWord}`);
      playUrl(assetUrl(correctRel), { onEnded: finish, onError: finish });
    };
    const afterChosen = () => {
      if (qz.session !== s) return;
      setQuizAudioStatus('');
      playUrl(assetUrl(clipRel), { onEnded: afterFeedback, onError: afterFeedback });
    };
    if (chosenRel) {
      setQuizAudioStatus(`Твой ответ: ${chosenWord}`);
      playUrl(assetUrl(chosenRel), { onEnded: afterChosen, onError: afterChosen });
    } else {
      afterChosen();
    }
  }

  function nextQuestion() {
    const s = qz.session;
    if (!s) return;
    stopPlayback();
    setQuizAudioStatus('');
    if (s.index + 1 >= s.questions.length) {
      showQuizResult();
      return;
    }
    s.index += 1;
    renderQuestion();
  }

  function showQuizResult() {
    const s = qz.session;
    if (!s) return;
    stopPlayback();
    setQuizAudioStatus('');
    const total = s.questions.length;
    const c = s.correctCount;
    const share = total ? c / total : 0;
    let title, emoji, stars, text;
    if (share >= 0.9) {
      title = 'Невероятно!'; emoji = '🏆'; stars = '⭐⭐⭐';
      text = `Правильных ответов: ${c} из ${total}. Ты настоящий знаток животных!`;
    } else if (share >= 0.6) {
      title = 'Здорово!'; emoji = '🎉'; stars = '⭐⭐☆';
      text = `Правильных ответов: ${c} из ${total}. Отличный результат — попробуй ещё, чтобы собрать все звёзды!`;
    } else if (share >= 0.3) {
      title = 'Хорошее начало!'; emoji = '🌟'; stars = '⭐☆☆';
      text = `Правильных ответов: ${c} из ${total}. Ты уже много знаешь — в следующий раз получится ещё лучше!`;
    } else {
      title = 'Тренируемся дальше!'; emoji = '🌱'; stars = '☆☆☆';
      text = `Правильных ответов: ${c} из ${total}. Ничего страшного! Послушай карточки и попробуй ещё раз.`;
    }
    qel.resultEmoji.textContent = emoji;
    qel.resultTitle.textContent = title;
    qel.resultText.textContent = text;
    qel.resultStars.textContent = stars;
    showQuizPanel('result');
    playUrl(assetUrl(FEEDBACK_BASE + (share >= 0.6 ? FEEDBACK.finishGood : FEEDBACK.finishNeutral)), {
      onEnded: () => {}, onError: () => {},
    });
  }

  load();
})();
