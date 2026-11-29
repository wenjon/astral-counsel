/**
 * Astral Oracle front-end state machine.
 *
 * The interface language is the page locale; the model's reply language follows
 * the user's last message. State for the anonymous session lives in
 * sessionStorage so a reload resumes the same conversation.
 */
(function () {
  'use strict';

  var root = document.querySelector('.lpo-oracle');
  if (!root) return;

  var REST = root.getAttribute('data-rest');
  var NONCE = root.getAttribute('data-nonce');
  var UI = root.getAttribute('data-locale') || 'en';

  var state = {
    phase: 'intake',
    mode: 'full',
    token: sessionStorage.getItem('lpoAstralToken') || '',
    chart: null,
    messages: [],
    knowledgeMode: sessionStorage.getItem('lpoAstralSources') === '1'
  };

  var STRINGS = {
    en: {
      retry: 'The service is temporarily unavailable. Please retry.',
      expired: 'This session has expired. Start a new reading.',
      turnLimit: 'This reading has reached its limit. Please start a new one.',
      placeholder: 'Ask your question…'
    },
    zh: {
      retry: '服务暂时不可用，请重试。',
      expired: '本次会话已过期，请开始新的解读。',
      turnLimit: '本次解读已达上限，请重新开始。',
      placeholder: '输入你的问题…'
    }
  };
  var t = STRINGS[UI] || STRINGS.en;

  function $(selector) { return root.querySelector(selector); }
  function test(id) { return root.querySelector('[data-testid="' + id + '"]'); }

  // Knowledge mode markup and state are owned by knowledge-mode.js, which
  // caches the panel in sessionStorage and removes it entirely in hidden mode.
  // This file only reads the flag for session bookkeeping; it must never show
  // or hide the panel itself or it would undo the other script's cleanup.
  function readKnowledgeFlag() {
    state.knowledgeMode = sessionStorage.getItem('lpoAstralSources') === '1';
  }

  function showError(code, retryable) {
    var status = $('.lpo-status');
    if (!status) return;
    var msg = t.retry;
    if (code === 'session_expired') msg = t.expired;
    if (code === 'turn_limit') msg = t.turnLimit;
    status.textContent = msg + (retryable ? ' (retry)' : '');
  }

  function api(path, payload) {
    return fetch(REST + path, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', 'X-WP-Nonce': NONCE },
      body: JSON.stringify(payload || {})
    }).then(function (response) {
      return response.json().then(function (body) {
        if (!response.ok) {
          var error = new Error(body.code || 'service_error');
          error.code = body.code;
          error.retryable = !!body.retryable;
          throw error;
        }
        return body;
      });
    });
  }

  function addMessage(role, content) {
    var box = test('oracle-message');
    if (!box) return;
    var el = document.createElement('div');
    el.className = 'lpo-message';
    el.setAttribute('data-role', role);
    // A distinct test id per message item: the scroll container already owns
    // "oracle-message", so reusing it would match both in browser tests.
    el.setAttribute('data-testid', 'oracle-message-item');
    el.textContent = content;
    box.appendChild(el);
    box.scrollTop = box.scrollHeight;
  }

  /** Rebuild a session from the token kept in sessionStorage after a reload. */
  function resumeSession() {
    if (!state.token) return;
    fetch(REST + '/sessions/' + encodeURIComponent(state.token), {
      method: 'GET',
      headers: { 'X-WP-Nonce': NONCE }
    }).then(function (response) {
      if (!response.ok) throw new Error('session_expired');
      return response.json();
    }).then(function (body) {
      state.chart = body.chart || null;
      state.messages = Array.isArray(body.messages) ? body.messages : [];
      var box = test('oracle-message');
      if (box) box.textContent = '';
      state.messages.forEach(function (m) {
        addMessage(m.role === 'user' ? 'user' : 'assistant', m.content || '');
      });
      if (state.chart) renderChart(state.chart);
      state.phase = 'chat';
    }).catch(function () {
      // An expired or unknown token must not leave a dead session behind.
      state.token = '';
      sessionStorage.removeItem('lpoAstralToken');
      showError('session_expired', false);
    });
  }

  function renderChart(chart) {
    var summary = test('chart-summary');
    if (!summary) return;
    summary.hidden = false;
    var parts = [];
    Object.keys(chart.placements || {}).forEach(function (name) {
      var p = chart.placements[name];
      if (p && p.sign) parts.push(name + ': ' + p.sign);
    });
    summary.textContent = (chart.precision || 'approximate') + ' — ' + parts.join(', ');
  }

  function renderReport(report) {
    var section = test('report');
    if (!section) return;
    section.hidden = false;
    section.textContent = '';
    ['sky_signature', 'current_pattern', 'lessons_and_friction',
     'favorable_timing', 'lucky_practices', 'grounded_next_step'].forEach(function (key) {
      var h = document.createElement('h3');
      h.textContent = key.replace(/_/g, ' ');
      var p = document.createElement('p');
      p.textContent = Array.isArray(report[key]) ? report[key].join(', ') : (report[key] || '');
      section.appendChild(h);
      section.appendChild(p);
    });
  }

  var cityTimer = null;
  /** Debounced city autocomplete from the REST /places proxy. */
  function onCityInput() {
    var input = test('birth-city');
    var list = test('city-candidates');
    if (!input || !list) return;
    var query = input.value.trim();
    if (cityTimer) clearTimeout(cityTimer);
    if (query.length < 2) { list.innerHTML = ''; return; }
    cityTimer = setTimeout(function () {
      fetch(REST + '/places', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', 'X-WP-Nonce': NONCE },
        body: JSON.stringify({ query: query })
      }).then(function (r) { return r.ok ? r.json() : []; })
        .then(function (places) {
          list.innerHTML = '';
          (Array.isArray(places) ? places : []).forEach(function (p) {
            var name = p && (p.display_name || p.name);
            if (!name) return;
            var option = document.createElement('option');
            option.value = name;
            list.appendChild(option);
          });
        }).catch(function () { /* autocomplete is best-effort */ });
    }, 300);
  }

  function onIntake(event) {
    event.preventDefault();
    var data = new FormData(event.target);
    state.mode = data.get('mode') || 'full';
    var payload = {
      mode: state.mode,
      locale: UI === 'zh' ? 'zh_CN' : 'en',
      birth_date: data.get('birth_date'),
      birth_time: state.mode === 'full' ? data.get('birth_time') : null,
      birth_city: data.get('birth_city')
    };
    api('/sessions', payload).then(function (body) {
      state.token = body.session_token;
      state.chart = body.chart;
      sessionStorage.setItem('lpoAstralToken', state.token);
      renderChart(body.chart);
      if (body.opening_message) addMessage('assistant', body.opening_message);
      state.phase = 'chat';
    }).catch(function (err) { showError(err.code, err.retryable); });
  }

  function onMessage(event) {
    event.preventDefault();
    if (!state.token) { showError('session_expired', false); return; }
    var input = test('chat-input');
    var text = input ? input.value.trim() : '';
    if (!text) return;
    addMessage('user', text);
    if (input) input.value = '';
    var btn = test('send-message');
    if (btn) btn.disabled = true;
    api('/sessions/' + state.token + '/messages', { message: text }).then(function (body) {
      addMessage('assistant', body.content || '');
    }).catch(function (err) { showError(err.code, err.retryable); })
      .then(function () { if (btn) btn.disabled = false; });
  }

  function onReveal() {
    if (!state.token) { showError('session_expired', false); return; }
    api('/sessions/' + state.token + '/reading', {}).then(function (body) {
      renderReport(body);
    }).catch(function (err) { showError(err.code, err.retryable); });
  }

  /** Bind the stored anonymous session to the signed-in WordPress user. */
  function syncUser() {
    fetch(REST + '/me').then(function (response) {
      return response.ok ? response.json() : null;
    }).then(function (me) {
      if (me && me.logged_in && state.token) {
        api('/sessions/' + encodeURIComponent(state.token) + '/associate', {})
          .catch(function () { /* binding is best-effort */ });
      }
    }).catch(function () { /* best-effort */ });
  }

  function init() {
    readKnowledgeFlag();
    var intake = test('intake-form');
    var chat = root.querySelector('.lpo-chat-form');
    var reveal = test('reveal-reading');
    var city = test('birth-city');
    if (intake) intake.addEventListener('submit', onIntake);
    if (city) city.addEventListener('input', onCityInput);
    if (chat) chat.addEventListener('submit', onMessage);
    if (reveal) reveal.addEventListener('click', onReveal);
    var input = test('chat-input');
    if (input) input.placeholder = t.placeholder;
    if (state.token) resumeSession();
    syncUser();
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})();
