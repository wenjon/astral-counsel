/**
 * Knowledge mode is a session-scoped opt-in.
 *
 * The URL parameter astral_sources=1 enables it and makes the server ship the
 * article markup; =0 disables it immediately. State is kept in sessionStorage
 * so it survives reloads and language switches but dies with the browser
 * session. The server never ships article bodies unless this flag is on: when
 * the flag was set on a previous page (a reload or a language switch), the
 * browser restores the cached markup instead of asking the server again.
 */
(function () {
  'use strict';

  var STATE_KEY = 'lpoAstralSources';
  var MARKUP_KEY = 'lpoAstralNotesMarkup';
  var PANEL_TEST_ID = 'knowledge-notes';

  function paramValue() {
    try {
      return new URLSearchParams(window.location.search).get('astral_sources');
    } catch (e) {
      return null;
    }
  }

  function storageGet(key) {
    try {
      return window.sessionStorage.getItem(key);
    } catch (e) {
      return null;
    }
  }

  function storageSet(key, value) {
    try {
      window.sessionStorage.setItem(key, value);
    } catch (e) {
      /* storage unavailable: fall back to in-memory state for this page */
    }
  }

  function storageRemove(key) {
    try {
      window.sessionStorage.removeItem(key);
    } catch (e) {
      /* ignore */
    }
  }

  function readState() {
    return storageGet(STATE_KEY) === '1';
  }

  function panels() {
    return document.querySelectorAll('[data-testid="' + PANEL_TEST_ID + '"]');
  }

  /** Cache the server-rendered panel markup so reloads need no new request. */
  function cacheMarkup() {
    var list = panels();
    for (var i = 0; i < list.length; i++) {
      storageSet(MARKUP_KEY, list[i].outerHTML);
      return;
    }
  }

  /** Restore cached markup into the page shell when the server omitted it. */
  function restoreMarkup() {
    if (panels().length > 0) {
      return;
    }
    var cached = storageGet(MARKUP_KEY);
    var root = document.querySelector('.lpo-oracle');
    if (!cached || !root) {
      return;
    }
    var holder = document.createElement('div');
    holder.innerHTML = cached;
    var panel = holder.querySelector('[data-testid="' + PANEL_TEST_ID + '"]');
    if (panel) {
      root.appendChild(panel);
    }
  }

  /** Remove the panel entirely so hidden mode leaks no markup at all. */
  function removePanels() {
    var list = panels();
    for (var i = 0; i < list.length; i++) {
      if (list[i].parentNode) {
        list[i].parentNode.removeChild(list[i]);
      }
    }
  }

  /** Resolve and persist state from the URL. Returns the effective boolean. */
  function resolve() {
    var value = paramValue();
    var state = readState();
    if (value === '1') {
      state = true;
    } else if (value === '0') {
      state = false;
    }
    if (state) {
      storageSet(STATE_KEY, '1');
    } else {
      storageRemove(STATE_KEY);
      storageRemove(MARKUP_KEY);
    }
    return state;
  }

  function apply(enabled) {
    if (enabled) {
      restoreMarkup();
      cacheMarkup();
    } else {
      removePanels();
    }
  }

  function init() {
    apply(resolve());
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }

  // Expose for tests and for the language-switch link to re-evaluate state.
  window.LPOKnowledgeMode = {
    resolve: resolve,
    apply: apply,
    storageKey: STATE_KEY
  };
})();
