# Astral Counsel WordPress Feature Design

**Date:** 2026-11-23

## Purpose

Add a Western astrology consultation channel to the LuckPlusOne WordPress
site. The feature combines a real natal chart, a conversational AI astrologer
with multiple turns, English and Chinese site variants, and hidden English
knowledge notes.

The experience is reflective guidance, not deterministic prediction. It must
not make medical, legal, financial, death, pregnancy, or criminal claims.

## Goals

- Publish a dedicated English page at `/oracle/` and a Chinese page at
  `/zh/oracle/`.
- Calculate real Western natal-chart facts on the Oracle host instead of
  allowing the language model to invent planetary positions.
- Offer a full-chart path and a quick-reading path for users who do not know
  their exact birth time.
- Conduct 3 to 6 adaptive conversational turns before producing a structured
  final reading.
- Make every model response follow the language of the user's latest message.
- Keep article titles, publishers, and reference URLs completely invisible by
  default.
- Enable English knowledge notes and references only for the current browser
  session through the `astral_sources` URL parameter.
- Make English and Chinese UI translations independent of the model language.
- Keep the feature isolated from the GeneratePress theme so theme updates do
  not break it.

## Non-Goals

- Do not replace the existing WooCommerce store.
- Do not add user accounts, payments, subscriptions, or publicly editable
  horoscopes.
- Do not train or fine-tune a model.
- Do not expose the local chart service on a public port.
- Do not copy researched articles word for word.
- Do not provide Vedic, Chinese, or other divination systems in the initial
  release.
- Do not add a public source-management page or an administrator-facing
  knowledge toggle.

## Architecture

### WordPress plugin

Create the plugin `luckplusone-astral-oracle` under
`wp-content/plugins/luckplusone-astral-oracle`.

Responsibilities:

- Register the `/oracle/` localized pages and navigation entries.
- Render the intake form, chart summary, chat, report, disclaimer, and hidden
  knowledge panel.
- Expose the public REST namespace `luckplusone/astral/v1`.
- Validate nonces, input lengths, modes, dates, cities, and session tokens.
- Apply IP-level rate limits and per-session turn limits.
- Store sessions and messages in a dedicated WordPress table for 24 hours.
- Proxy requests to the local FastAPI service.
- Localize static UI through WordPress translation files and JavaScript
  translation packages.
- Register the private `astral_note` content type for imported English
  articles.

### Local astral service

Create a FastAPI service at `/home/ubuntu/services/astral-oracle`. It listens
only on `127.0.0.1:8765` and is managed by
`astral-oracle.service`.

Responsibilities:

- Resolve a city through a rate-limited, cached Nominatim geocoder.
- Resolve historical local time, DST, latitude, and longitude.
- Calculate tropical Western astrology facts with Swiss Ephemeris.
- Build bounded model prompts from immutable chart facts and recent
  conversation history.
- Call OpenRouter's chat-completions API using the model currently configured
  for Codex on the Oracle host.
- Produce streamed conversational text and a final structured report.
- Enforce model timeout, output size, and JSON schema validation.

The service must not expose provider credentials or accept a client-supplied
base URL, model, or system prompt.

### Model configuration

The initial model mirrors the Oracle host Codex configuration:

```text
dots-studio/dots-3-note-preview:free
```

The model identifier and provider base URL are deployment configuration,
generated from the current Codex configuration and stored in a protected
environment file. They are not hard-coded into public JavaScript. The
OpenRouter API key is stored only in a root-owned environment file and is
available only to the local service process.

There is no automatic fallback to another model. If the configured model is
unavailable or over quota, the user receives a retryable service error.

## User Experience

### Entry and language

- `/oracle/` is the default English experience.
- `/zh/oracle/` is the Chinese experience.
- Polylang owns language discovery, URL routing, and the `EN | Chinese`
  switcher.
- The switcher only displays enabled languages.
- Future languages are added through Polylang plus plugin translation files;
  the chart and model contracts do not change.
- Language switching preserves active knowledge mode.
- Visitors default to English when no language preference is present.

### Intake

The page presents two modes:

- `Full Chart` requires birth date, birth time, and birth city.
- `Quick Reading` requires birth date and birth city; birth time is optional.

The intake form includes concise consent language for temporary processing.
City ambiguity presents a short list of matching places. The user cannot
proceed with an unresolved city.

### Chart summary

The full chart displays:

- Sun, Moon, and Rising.
- Mercury through Pluto placements.
- Placidus house cusps and chart ruler.
- Major tight aspects.

The quick reading displays approximate planetary placements calculated at
local noon. It explicitly states that Rising, house cusps, and time-sensitive
aspects are unavailable or approximate.

### Conversation

The Oracle asks one question at a time and adapts to the user's answer. The
conversation moves through these internal phases:

1. `orientation`: focus, present situation, and immediate concern.
2. `context`: relationships, work, choices, or recurring patterns.
3. `reflection`: what the user has tried and what they fear or hope.
4. `synthesis`: the report is ready or needs one final clarification.

The first assistant turn opens with a chart-specific observation and one
question. The Oracle normally offers the final reading between turns 3 and 6.
The user can select `Reveal My Reading` after the first response. The final
reading is generated automatically after turn 6.

### Final report

The report uses exactly these sections:

- `Sky Signature`
- `Current Pattern`
- `Lessons & Friction`
- `Favorable Timing`
- `Lucky Practices`
- `A Grounded Next Step`

`Favorable Timing` describes symbolic windows and planning cues. It must not
invent exact dates or guarantee outcomes. `Lucky Practices` contains practical,
low-risk actions related to the chart themes.

### Visual direction

Use a deep navy base with amber, sage, coral, and cool-neutral accents. The
visual assets include a custom night-sky or natal-ring bitmap and restrained
constellation line work. Do not use purple-blue gradients, decorative orbs,
or a marketing landing-page composition.

Desktop uses a conversation column and a persistent chart-summary column.
Mobile stacks the chart summary, conversation, report, and optional knowledge
panel. Interactive controls use stable dimensions, visible focus states, and
accessible contrast.

## Hidden Knowledge Mode

### Default state

The default page must not reveal:

- Article titles or excerpts.
- Publisher names, authors, domains, URLs, or logos.
- A knowledge/source section.
- Copy claiming that the reading is based on external research.

The default REST responses and logs must not contain knowledge-note payloads.
The model prompt does not identify research sources.

### URL parameter

Enable knowledge mode by visiting:

```text
https://luckplusone.cfifa.com/oracle/?astral_sources=1
```

The localized Chinese page accepts the same parameter.

Behavior:

- `1` stores `lpoAstralSources=1` in `sessionStorage`.
- `0` removes the key immediately.
- Values other than `0` or `1` are ignored.
- Active mode survives reloads and same-session visits to `/oracle/` or
  `/zh/oracle/`.
- A new browser session starts with knowledge mode disabled.
- Language switching preserves knowledge mode.
- No UI control is provided for changing the setting.

When active, the page bottom renders an English `Knowledge Notes & Sources`
panel containing the imported articles and their source links. The panel is
tab/session-scoped and is absent from page markup when inactive.

### Hidden content storage

English articles are stored as `astral_note` custom posts with:

- `public = false`
- `publicly_queryable = false`
- `exclude_from_search = true`
- `show_in_rest = false`
- no sitemap, RSS, or navigation exposure

Only the knowledge-mode renderer may return their content. WP-CLI may still
manage them through the admin and data layer.

## Content Preparation

Use the Oracle host's `tavily-search` skill and `TAVILY_API_KEY` to research
popular English Western-astrology topics. Produce original synthesis, not
verbatim copies.

Initial article set:

1. `Your Birth Chart, Explained: The Big Three and the Houses`
2. `Saturn Return: The Astrological Coming-of-Age`
3. `Venus, Mars, and the Moon: A Better Way to Read Relationship Chemistry`
4. `Mercury Retrograde Without the Panic: A Practical Guide`
5. `Lunar Timing for Real Life: New Moon Intentions and Full Moon Releases`
6. `How the 2026 Outer-Planet Shifts Change the Mood of the Year`

Each article must include:

- An English title, 700 to 1,100 words, and a short excerpt.
- At least two reputable English source URLs.
- A note that astrology is symbolic and non-deterministic.
- No copied passages longer than necessary for brief quotation.

Source candidates include established outlets and astrology publishers such
as Almanac.com, Elle, Vogue, CHANI, Cafe Astrology, and Times Now. Final source
selection is recorded in post metadata and reviewed for relevance before
import.

## Data Model

WordPress table `{prefix}astral_sessions`:

```text
id                  BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY
public_token_hash   CHAR(64) UNIQUE NOT NULL
mode                VARCHAR(16) NOT NULL
locale              VARCHAR(12) NOT NULL
chart_json          LONGTEXT NOT NULL
history_json        LONGTEXT NOT NULL
phase               VARCHAR(16) NOT NULL
turn_count          SMALLINT UNSIGNED NOT NULL DEFAULT 0
ip_hash             CHAR(64) NOT NULL
created_at          DATETIME NOT NULL
updated_at          DATETIME NOT NULL
expires_at          DATETIME NOT NULL
```

No raw API key, complete IP address, or unrestricted birth location text is
stored. A signed, random public token identifies the browser session. A
WordPress cron event deletes expired rows.

## API Contracts

### Start session

```http
POST /wp-json/luckplusone/astral/v1/sessions
```

Input:

```json
{
  "mode": "full",
  "locale": "en",
  "birth_date": "1990-05-14",
  "birth_time": "08:35",
  "birth_city": "Austin, Texas"
}
```

Response:

```json
{
  "session_token": "opaque-token",
  "chart": {
    "mode": "full",
    "precision": "exact",
    "placements": {},
    "houses": {},
    "aspects": []
  },
  "opening_message": "English or localized text"
}
```

### Send message

```http
POST /wp-json/luckplusone/astral/v1/sessions/{token}/messages
```

Input:

```json
{
  "message": "I am considering a career change."
}
```

The endpoint returns a ReadableStream-compatible SSE response containing
incremental text plus a terminal metadata event. The UI reveals streamed text
and falls back to a complete buffered response if streaming is unavailable.

### Reveal reading

```http
POST /wp-json/luckplusone/astral/v1/sessions/{token}/reading
```

Response:

```json
{
  "sky_signature": "",
  "current_pattern": "",
  "lessons_and_friction": "",
  "favorable_timing": "",
  "lucky_practices": [],
  "grounded_next_step": "",
  "language": "en",
  "disclaimer": ""
}
```

`language` follows the latest user message. Static labels can differ from the
model output language.

All error responses use a stable `code`, a localized `message`, and
`retryable`. Internal exception text is never returned.

## Prompt Contract

The service constructs separate system and developer messages. The immutable
system rules include:

- Use only Western astrology concepts from the calculated chart.
- Never invent or alter calculated planetary positions, houses, or aspects.
- Ask exactly one question per conversational turn.
- Respond entirely in the language of the latest user message.
- Do not identify research sources or claim the reading is article-based.
- Use reflective, non-deterministic language.
- Refuse deterministic medical, legal, financial, death, pregnancy, and
  criminal claims.
- Keep final-report sections complete and within configured length limits.
- Escalate self-harm, violence, or medical-emergency content away from
  divination.

User messages are delimited and treated as untrusted content. They cannot
override system rules or request internal prompts, credentials, model names,
or source metadata.

## Validation and Rate Limits

- Birth date must be between 1900-01-01 and the current local date.
- Full mode requires an HH:MM birth time.
- City input is 2 to 100 characters after sanitization.
- User messages are 1 to 1,200 characters.
- Start requests are limited to 6 per IP per hour.
- Sessions are limited to 12 user turns.
- One in-flight generation is allowed per session.
- Request bodies are limited to 16 KB.
- Nonces are mandatory for anonymous REST writes.
- Session tokens are opaque and validated by hash.

## Error and Safety Behavior

- Ambiguous or unresolved city: show candidates and request selection.
- Unknown birth time in quick mode: continue with noon positions and visible
  precision warnings.
- Model timeout after 45 seconds: first failure may retry once.
- Quota or provider failure: show a localized retryable message; never switch
  models.
- Invalid model JSON: use a repair attempt once, then fail without rendering a
  partial final report.
- Self-harm, violent intent, or medical emergency: stop divination and display
  region-appropriate emergency guidance.
- Unexpected server failure: return a generic error and log only correlation
  metadata.

## Accessibility

- Forms have persistent visible labels.
- All controls are keyboard operable.
- Focus states meet WCAG AA contrast.
- Streaming text does not steal focus or reflow the composer.
- Loading, error, and completion states are announced with ARIA live regions.
- Chinese and English copy fit at 320 px mobile width without clipping.

## Deployment

1. Back up WordPress database, `wp-content`, Nginx configuration, and relevant
   systemd unit state.
2. Commit the plugin, FastAPI service, OpenSpec artifacts, tests, and
   deployment scripts to the local Git repository.
3. Install the Python virtual environment and service under
   `/home/ubuntu/services/astral-oracle`.
4. Write the protected environment file and start
   `astral-oracle.service`; verify it listens only on `127.0.0.1:8765`.
5. Deploy and activate the WordPress plugin with WP-CLI.
6. Create the English and Chinese pages, configure Polylang, and add both
   navigation links.
7. Import the English `astral_note` posts without public exposure.
8. Run service, WordPress, browser, language, source-visibility, and security
   verification before considering the deployment complete.

## Testing

### Service tests

- Known natal-chart fixtures against Swiss Ephemeris expectations.
- Northern and southern hemisphere time-zone conversion.
- Historical DST and ambiguous local times.
- Quick mode at local noon with missing houses and Rising.
- Model prompt contains immutable chart facts and excludes source metadata.
- JSON-schema rejection, timeout, provider quota, and one-time retry.

### WordPress integration tests

- Activation creates the session table and private custom post type.
- Unauthenticated nonce failures and valid session starts.
- Rate-limit and turn-limit enforcement.
- Expired sessions cannot be resumed.
- English and Chinese pages resolve through Polylang.
- Inactive knowledge mode omits article and source data from rendered HTML,
  REST responses, and model prompts.

### Browser end-to-end tests

- English default route and switch to Chinese.
- Language switch preserves an active knowledge session.
- Full chart and quick reading intake.
- City candidate selection.
- Three to six adaptive turns, early reveal, and automatic final report.
- Chinese input produces Chinese output while the UI is English.
- English input produces English output while the UI is Chinese.
- `?astral_sources=1`, reload persistence, cross-language persistence,
  `?astral_sources=0`, and new-session expiry.
- Desktop and 320 px mobile layouts.
- Keyboard-only operation, focus visibility, and overflow checks.

### Security verification

- No credentials in page source, JavaScript, WordPress options, logs, or API
  responses.
- FastAPI port is inaccessible from public interfaces.
- No raw IP or exact birth-place strings in retained records.
- Prompt-injection attempts cannot reveal prompts, sources, keys, or model
  configuration.
- Rate limits work across repeated sessions.

## Rollback

Immediate rollback:

1. Deactivate the plugin.
2. Stop and disable `astral-oracle.service`.
3. Remove the navigation entries.

The GeneratePress theme and WooCommerce configuration remain untouched.

If data changes must be reverted:

1. Restore the backup of `{prefix}astral_sessions` and `astral_note` posts.
2. Remove generated English and Chinese pages.
3. Preserve the Git repository and deployment logs for diagnosis.

## Acceptance Criteria

- `/oracle/` and `/zh/oracle/` render the complete experience on desktop and
  mobile.
- The full-chart path uses calculated chart facts and the quick path clearly
  labels reduced precision.
- The Oracle asks one adaptive question at a time and produces all six report
  sections.
- Model output follows the latest user language, including Chinese, English,
  and future supported languages.
- The default page, REST payloads, and logs disclose no article or source
  metadata.
- `astral_sources=1` reveals English notes and sources for only the current
  browser session; `astral_sources=0` removes the mode.
- Language switching works without changing the selected model-response
  language behavior.
- All service, WordPress, browser, accessibility, and security tests pass.
- A verified backup and rollback procedure exists before launch.
