/**
 * Knowledge mode is a session-scoped opt-in.
 *
 * The URL parameter astral_sources=1 enables it, =0 disables it immediately,
 * and any other value is ignored. State is kept in sessionStorage so it
 * survives reloads and language switches but dies with the browser session.
 * The server never ships article bodies unless this flag is on.
 */
(function () {
  'use strict';

  var STORAGE_KEY = 'lpoAstralSources';
  var PANEL_TEST_ID = 'knowledge-notes';

  function paramValue() {
    try {
      return new URLSearchParams(window.location.search).get('astral_sources');
    } catch (e) {
      return null;
    }
  }

  function readState() {
    try {
      return window.sessionStorage.getItem(STORAGE_KEY) === '1';
    } catch (e) {
      return false;
    }
  }

  function writeState(enabled) {
    try {
      if (enabled) {
        window.sessionStorage.setItem(STORAGE_KEY, '1');
      } else {
        window.sessionStorage.removeItem(STORAGE_KEY);
      }
    } catch (e) {
      /* storage unavailable: fall back to in-memory state for this page */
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
    writeState(state);
    return state;
  }

  /** Show or hide the panel element to match the resolved state. */
  function apply(enabled) {
    var panels = document.querySelectorAll('[data-testid="' + PANEL_TEST_ID + '"]');
    for (var i = 0; i < panels.length; i++) {
      panels[i].hidden = !enabled;
      panels[i].style.display = enabled ? '' : 'none';
    }
  }

  function init() {
    var enabled = resolve();
    apply(enabled);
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
    storageKey: STORAGE_KEY
  };
})();
