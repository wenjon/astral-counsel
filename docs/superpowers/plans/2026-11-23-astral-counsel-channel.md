# Astral Counsel WordPress 功能实施计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development
> (recommended) or superpowers:executing-plans to implement this plan task-by-task.
> Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 在 LuckPlusOne 上线匿名可用的西方占星多轮咨询频道，支持真实出生星盘、
英文/中文界面、隐藏知识来源和 Google-only 客户登录。

**Architecture:** WordPress 插件负责页面、会话、Google OAuth、私有知识内容和权限；
Oracle 主机上的 FastAPI 服务负责地理编码、Swiss Ephemeris 计算和 OpenRouter 调用。
所有公开流程默认匿名，只有结账、留言和管理员应急入口涉及身份。

**Tech Stack:** WordPress 7.1.5、PHP 8.3、WP-CLI、Polylang、WooCommerce、
FastAPI、Python 3.12、Swiss Ephemeris、pytest、Playwright、systemd、Nginx。

## Global Constraints

- 默认英文页面 `/oracle/`，中文页面 `/zh/oracle/`。
- 占星内容、星盘和多轮聊天 MUST 匿名可用。
- 普通用户前台 MUST 只显示 Google 登录，不显示邮箱/密码表单。
- 购物车匿名可用；结账和留言 MUST 要求 Google 登录。
- FastAPI MUST 只监听 `127.0.0.1:8765`。
- 模型 MUST 使用 `dots-studio/dots-3-note-preview:free`，不得静默切换。
- 默认页面、REST、模型提示词和日志 MUST NOT 包含文章或来源元数据。
- `?astral_sources=1` 仅对当前浏览器 sessionStorage 生效；`0` 清除。
- 会话最多保留 24 小时，每个会话最多 12 个用户轮次。
- 管理员应急入口 MUST 不出现在公开页面、sitemap、RSS 或 robots.txt。
- Google Client Secret、管理员密码、应急入口标识 MUST NOT 进入 Git。
- 任何响应不得返回 Google 邮箱、Provider Token 或完整原始 IP。

---

## 文件地图

```text
plugin/luckplusone-astral-oracle/
  luckplusone-astral-oracle.php
  includes/class-plugin.php
  includes/class-session-repository.php
  includes/class-rest-controller.php
  includes/class-google-auth.php
  includes/class-admin-entry.php
  includes/class-knowledge-notes.php
  includes/class-localization.php
  assets/css/oracle.css
  assets/js/oracle.js
  assets/images/astral-counsel.webp
  languages/luckplusone-astral-oracle.pot
  languages/luckplusone-astral-oracle-zh_CN.po

services/astral-oracle/
  pyproject.toml
  app/__init__.py
  app/main.py
  app/settings.py
  app/schemas.py
  app/chart.py
  app/geocoder.py
  app/prompts.py
  app/model.py
  tests/test_chart.py
  tests/test_geocoder.py
  tests/test_prompts.py
  tests/test_model.py
  tests/test_main.py

content/knowledge-notes/
  birth-chart-big-three.json
  saturn-return.json
  relationship-chemistry.json
  mercury-retrograde.json
  lunar-timing.json
  outer-planet-shifts-2026.json

tests/plugin/
  test-session-repository.php
  test-google-auth.php
  test-admin-entry.php
  test-knowledge-notes.php

tests/e2e/
  package.json
  playwright.config.ts
  tests/anonymous-consultation.spec.ts
  tests/localization.spec.ts
  tests/knowledge-mode.spec.ts
  tests/auth-and-commerce.spec.ts

deploy/
  systemd/astral-oracle.service
  nginx/luckplusone-auth.conf
  scripts/backup-luckplusone.sh
  scripts/configure-secrets.sh
  scripts/deploy.sh
  scripts/import-content.sh
```

职责边界：

- `chart.py` 只处理天文和时区，不读取用户原文以外的业务数据。
- `geocoder.py` 只处理地点候选和坐标，不调用模型。
- `prompts.py` 只生成受约束消息，不执行 HTTP。
- `model.py` 只执行 Provider HTTP、超时和 JSON 修复。
- `class-session-repository.php` 只管理会话数据，不渲染 UI。
- `class-google-auth.php` 只处理 OAuth 和身份映射。
- `class-knowledge-notes.php` 只管理私有文章和会话级展示。
- `oracle.js` 不包含模型名、Provider Key 或来源数据。

---

### Task 1: 建立仓库骨架与验证入口

**Files:**
- Create: `.gitignore`
- Create: `services/astral-oracle/pyproject.toml`
- Create: `plugin/luckplusone-astral-oracle/luckplusone-astral-oracle.php`
- Create: `plugin/luckplusone-astral-oracle/includes/class-plugin.php`
- Create: `tests/scaffold/test_layout.py`
- Create: `deploy/scripts/backup-luckplusone.sh`
- Create: `tests/e2e/package.json`

**Interfaces:**
- Consumes: 无。
- Produces: 可被 PHP、Python 和 Node 工具链发现的项目根目录；后续任务依赖固定路径。

- [ ] **Step 1: 写失败的结构测试**

`tests/scaffold/test_layout.py`：

```python
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[2]


def test_required_project_files_exist():
    required = [
        "plugin/luckplusone-astral-oracle/luckplusone-astral-oracle.php",
        "plugin/luckplusone-astral-oracle/includes/class-plugin.php",
        "services/astral-oracle/pyproject.toml",
        "deploy/scripts/backup-luckplusone.sh",
        "tests/e2e/package.json",
        ".gitignore",
    ]
    for relative in required:
        assert (PROJECT_ROOT / relative).is_file(), relative


def test_backup_script_declares_all_targets():
    script = (PROJECT_ROOT / "deploy/scripts/backup-luckplusone.sh").read_text(
        encoding="utf-8"
    )
    for token in [
        "wp-content",
        "/usr/local/bin/wp db export",
        "nginx.conf",
        "woocommerce_enable_guest_checkout",
        "comment_registration",
    ]:
        assert token in script


def test_backup_script_dry_run_lists_all_targets():
    import subprocess

    script = PROJECT_ROOT / "deploy/scripts/backup-luckplusone.sh"
    result = subprocess.run(
        ["bash", str(script), "--dry-run"],
        check=True,
        capture_output=True,
        text=True,
    )
    output = result.stdout
    for token in [
        "wp-content.tar.gz",
        "database.sql",
        "nginx.conf",
        "guest-checkout.txt",
        "comment-registration.txt",
    ]:
        assert token in output
```

- [ ] **Step 2: 运行测试并确认失败**

```bash
python -m pytest tests/scaffold/test_layout.py -v
```

Expected: FAIL，首先报插件入口文件不存在。

- [ ] **Step 3: 创建最小骨架**

`.gitignore`：

```gitignore
.env
*.env
*.log
node_modules/
.venv/
__pycache__/
.pytest_cache/
test-results/
playwright-report/
secrets/
```

插件入口：

```php
<?php
/**
 * Plugin Name: LuckPlusOne Astral Oracle
 * Description: Anonymous Western astrology consultation, Google identity, and hidden knowledge notes.
 * Version: 0.1.0
 * Requires PHP: 8.2
 * Text Domain: luckplusone-astral-oracle
 * Domain Path: /languages
 */

defined('ABSPATH') || exit;

require_once __DIR__ . '/includes/class-plugin.php';

register_activation_hook(__FILE__, ['LPO_Astral_Plugin', 'activate']);
register_deactivation_hook(__FILE__, ['LPO_Astral_Plugin', 'deactivate']);

add_action('plugins_loaded', static function (): void {
    LPO_Astral_Plugin::instance()->boot();
});
```

`includes/class-plugin.php` 提供可加载的最小生命周期外壳；Task 4 再扩展其数据逻辑：

```php
<?php

defined('ABSPATH') || exit;

final class LPO_Astral_Plugin {
    private static ?self $instance = null;

    public static function instance(): self {
        return self::$instance ??= new self();
    }

    public static function activate(): void {}
    public static function deactivate(): void {}
    public function boot(): void {}
}
```

`services/astral-oracle/pyproject.toml`：

```toml
[project]
name = "astral-oracle"
version = "0.1.0"
requires-python = ">=3.12"
dependencies = [
  "fastapi==0.115.6",
  "httpx==0.28.1",
  "pydantic==2.10.5",
  "pyswisseph==2.10.3.2",
  "timezonefinder==6.5.9",
  "uvicorn==0.34.0",
]

[project.optional-dependencies]
test = ["pytest==8.3.4", "pytest-asyncio==0.25.2", "respx==0.22.0"]

[tool.pytest.ini_options]
pythonpath = ["."]
asyncio_mode = "auto"
```

`deploy/scripts/backup-luckplusone.sh`：

```bash
#!/usr/bin/env bash
set -euo pipefail

SITE_ROOT="${SITE_ROOT:-/srv/www/luckplusone}"
BACKUP_ROOT="${BACKUP_ROOT:-/home/ubuntu/backups/luckplusone}"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
TARGET="$BACKUP_ROOT/$STAMP"

DRY_RUN=0
if [ "${1:-}" = "--dry-run" ]; then
  DRY_RUN=1
fi

if [ "$DRY_RUN" -eq 0 ]; then
  mkdir -p "$TARGET"
  tar -C "$SITE_ROOT" -czf "$TARGET/wp-content.tar.gz" wp-content
  /usr/local/bin/wp db export "$TARGET/database.sql" --path="$SITE_ROOT"
  cp /etc/nginx/nginx.conf "$TARGET/nginx.conf"
  /usr/local/bin/wp option get woocommerce_enable_guest_checkout \
    --path="$SITE_ROOT" > "$TARGET/guest-checkout.txt" 2>/dev/null || true
  /usr/local/bin/wp option get comment_registration \
    --path="$SITE_ROOT" > "$TARGET/comment-registration.txt" 2>/dev/null || true
else
  printf '+ mkdir -p %s\n' "$TARGET"
  printf '+ tar -> %s\n' "$TARGET/wp-content.tar.gz"
  printf '+ wp db export -> %s\n' "$TARGET/database.sql"
  printf '+ cp nginx -> %s\n' "$TARGET/nginx.conf"
  printf '+ wp option get woocommerce_enable_guest_checkout -> %s\n' \
    "$TARGET/guest-checkout.txt"
  printf '+ wp option get comment_registration -> %s\n' \
    "$TARGET/comment-registration.txt"
fi
printf '%s\n' "$TARGET"
```

`tests/e2e/package.json`：

```json
{
  "name": "luckplusone-astral-e2e",
  "private": true,
  "scripts": {
    "test": "playwright test"
  },
  "devDependencies": {
    "@playwright/test": "1.50.1"
  }
}
```

- [ ] **Step 4: 运行结构检查**

```bash
python -m pytest tests/scaffold/test_layout.py -v
php -l plugin/luckplusone-astral-oracle/luckplusone-astral-oracle.php
```

Expected: `3 passed` 和 `No syntax errors detected`。

- [ ] **Step 5: 提交**

```bash
git add .gitignore services plugin tests/scaffold deploy tests/e2e/package.json
git update-index --chmod=+x deploy/scripts/backup-luckplusone.sh
git commit -m "chore: scaffold astral counsel project"
```

---

### Task 2: 实现真实星盘与城市解析

**Files:**
- Create: `services/astral-oracle/app/schemas.py`
- Create: `services/astral-oracle/app/chart.py`
- Create: `services/astral-oracle/app/geocoder.py`
- Create: `services/astral-oracle/tests/test_chart.py`
- Create: `services/astral-oracle/tests/test_geocoder.py`

**Interfaces:**
- Consumes: `ChartRequest(mode, birth_date, birth_time, latitude, longitude, timezone)`。
- Produces: `compute_chart(request) -> ChartResult`；`resolve_city(query) -> list[Place]`。

- [ ] **Step 1: 写星盘失败测试**

`tests/test_chart.py`：

```python
from datetime import date, time

import pytest

from app.chart import compute_chart
from app.schemas import ChartRequest


def test_equinox_sun_is_zero_aries():
    result = compute_chart(
        ChartRequest(
            mode="full",
            birth_date=date(2000, 3, 20),
            birth_time=time(7, 35),
            latitude=51.4779,
            longitude=0.0,
            timezone="UTC",
        )
    )
    assert result.placements["Sun"].sign == "Aries"
    assert abs(result.placements["Sun"].longitude % 30) < 0.2


def test_quick_mode_has_no_rising_or_houses():
    result = compute_chart(
        ChartRequest(
            mode="quick",
            birth_date=date(1990, 5, 14),
            birth_time=None,
            latitude=30.2672,
            longitude=-97.7431,
            timezone="America/Chicago",
        )
    )
    assert result.precision == "approximate"
    assert result.rising is None
    assert result.houses == []
    assert result.placements["Sun"].sign == "Taurus"


def test_dst_local_time_matches_same_utc_instant():
    local = compute_chart(
        ChartRequest(
            mode="full",
            birth_date=date(2024, 7, 1),
            birth_time=time(12, 0),
            latitude=40.7128,
            longitude=-74.0060,
            timezone="America/New_York",
        )
    )
    utc = compute_chart(
        ChartRequest(
            mode="full",
            birth_date=date(2024, 7, 1),
            birth_time=time(16, 0),
            latitude=40.7128,
            longitude=-74.0060,
            timezone="UTC",
        )
    )
    for name in local.placements:
        assert abs(
            local.placements[name].longitude
            - utc.placements[name].longitude
        ) < 0.001


def test_hemispheres_do_not_change_geocentric_planets():
    north = compute_chart(
        ChartRequest(
            mode="full",
            birth_date=date(2000, 1, 1),
            birth_time=time(12, 0),
            latitude=51.4779,
            longitude=0.0,
            timezone="UTC",
        )
    )
    south = compute_chart(
        ChartRequest(
            mode="full",
            birth_date=date(2000, 1, 1),
            birth_time=time(23, 0),
            latitude=-33.8688,
            longitude=151.2093,
            timezone="Australia/Sydney",
        )
    )
    for name in north.placements:
        assert north.placements[name].longitude == pytest.approx(
            south.placements[name].longitude, abs=0.001
        )
    assert north.rising.longitude != pytest.approx(
        south.rising.longitude, abs=0.001
    )
```

- [ ] **Step 2: 运行星盘测试并确认失败**

```bash
cd services/astral-oracle
python -m pytest tests/test_chart.py -v
```

Expected: FAIL with `ModuleNotFoundError: app.chart` 或 `compute_chart` 不存在。

- [ ] **Step 3: 实现星盘最小逻辑**

`app/schemas.py`：

```python
from datetime import date, time
from typing import Literal

from pydantic import BaseModel, Field


class ChartRequest(BaseModel):
    mode: Literal["full", "quick"]
    birth_date: date
    birth_time: time | None = None
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    timezone: str


class Placement(BaseModel):
    longitude: float
    sign: str
    degree_in_sign: float


class ChartResult(BaseModel):
    precision: Literal["exact", "approximate"]
    placements: dict[str, Placement]
    rising: Placement | None
    houses: list[float]
    aspects: list[dict[str, str | float]]
```

`app/chart.py`：

```python
from datetime import datetime, time, timezone
from zoneinfo import ZoneInfo

import swisseph as swe

from app.schemas import ChartRequest, ChartResult, Placement

SIGNS = [
    "Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo",
    "Libra", "Scorpio", "Sagittarius", "Capricorn", "Aquarius", "Pisces",
]
PLANETS = {
    "Sun": swe.SUN, "Moon": swe.MOON, "Mercury": swe.MERCURY,
    "Venus": swe.VENUS, "Mars": swe.MARS, "Jupiter": swe.JUPITER,
    "Saturn": swe.SATURN, "Uranus": swe.URANUS, "Neptune": swe.NEPTUNE,
    "Pluto": swe.PLUTO,
}


def _placement(longitude: float) -> Placement:
    normalized = longitude % 360
    index = int(normalized // 30)
    return Placement(
        longitude=normalized,
        sign=SIGNS[index],
        degree_in_sign=normalized % 30,
    )


def _julian_day(request: ChartRequest) -> float:
    local_time = (
        time(12, 0)
        if request.mode == "quick"
        else request.birth_time
    )
    local_dt = datetime.combine(request.birth_date, local_time)
    aware = local_dt.replace(tzinfo=ZoneInfo(request.timezone))
    utc = aware.astimezone(timezone.utc)
    return swe.julday(
        utc.year, utc.month, utc.day,
        utc.hour + utc.minute / 60 + utc.second / 3600,
    )


def compute_chart(request: ChartRequest) -> ChartResult:
    jd = _julian_day(request)
    placements = {
        name: _placement(swe.calc_ut(jd, planet)[0][0])
        for name, planet in PLANETS.items()
    }
    if request.mode == "quick":
        return ChartResult(
            precision="approximate",
            placements=placements,
            rising=None,
            houses=[],
            aspects=[],
        )

    cusps, ascmc = swe.houses_ex(
        jd, request.latitude, request.longitude, b"P"
    )
    return ChartResult(
        precision="exact",
        placements=placements,
        rising=_placement(ascmc[0]),
        houses=[float(value) % 360 for value in cusps],
        aspects=_major_aspects(placements),
    )


def _major_aspects(placements: dict[str, Placement]) -> list[dict[str, str | float]]:
    names = list(placements)
    aspects = []
    for left_index, left_name in enumerate(names):
        for right_name in names[left_index + 1:]:
            delta = abs(
                placements[left_name].longitude
                - placements[right_name].longitude
            ) % 360
            angle = min(delta, 360 - delta)
            for target, name in [(0, "conjunction"), (60, "sextile"),
                                 (90, "square"), (120, "trine"),
                                 (180, "opposition")]:
                if abs(angle - target) <= 3:
                    aspects.append({
                        "left": left_name,
                        "right": right_name,
                        "type": name,
                        "orb": round(angle - target, 2),
                    })
    return aspects
```

- [ ] **Step 4: 运行星盘测试**

```bash
cd services/astral-oracle
python -m pytest tests/test_chart.py -v
```

Expected: PASS；如果 ARM64 wheel 不可用，先运行
`pip install pyswisseph==2.10.3.2` 并记录构建命令，不修改测试期望。

- [ ] **Step 5: 写城市解析失败测试**

`tests/test_geocoder.py`：

```python
import pytest

from app.geocoder import GeocoderError, resolve_city


@pytest.mark.asyncio
async def test_geocoder_returns_multiple_candidates(monkeypatch):
    class Response:
        def raise_for_status(self): return None
        def json(self):
            return [
                {"display_name": "Austin, Texas, USA",
                 "lat": "30.2672", "lon": "-97.7431"},
                {"display_name": "Austin, Minnesota, USA",
                 "lat": "43.6666", "lon": "-92.9746"},
            ]

    class Client:
        async def get(self, *args, **kwargs): return Response()

    places = await resolve_city("Austin", client=Client())
    assert len(places) == 2
    assert places[0].latitude == 30.2672


@pytest.mark.asyncio
async def test_geocoder_rejects_empty_result(monkeypatch):
    class Response:
        def raise_for_status(self): return None
        def json(self): return []

    class Client:
        async def get(self, *args, **kwargs): return Response()

    with pytest.raises(GeocoderError, match="city_not_found"):
        await resolve_city("No Such Place Xyz", client=Client())
```

- [ ] **Step 6: 实现城市解析并运行测试**

在 `app/geocoder.py` 中定义：

```python
from dataclasses import dataclass
import httpx


class GeocoderError(Exception):
    def __init__(self, code: str):
        self.code = code


@dataclass(frozen=True)
class Place:
    display_name: str
    latitude: float
    longitude: float


async def resolve_city(query: str, client: httpx.AsyncClient | None = None) -> list[Place]:
    query = query.strip()
    if not 2 <= len(query) <= 100:
        raise GeocoderError("invalid_city")
    owned = client is None
    client = client or httpx.AsyncClient(timeout=8)
    try:
        response = await client.get(
            "https://nominatim.openstreetmap.org/search",
            params={"q": query, "format": "jsonv2", "limit": 5},
            headers={"User-Agent": "LuckPlusOne-Astral/0.1 (https://luckplusone.cfifa.com)"},
        )
        response.raise_for_status()
        rows = response.json()
        if not rows:
            raise GeocoderError("city_not_found")
        return [
            Place(
                display_name=row["display_name"],
                latitude=float(row["lat"]),
                longitude=float(row["lon"]),
            )
            for row in rows
        ]
    finally:
        if owned:
            await client.aclose()
```

```bash
cd services/astral-oracle
python -m pytest tests/test_chart.py tests/test_geocoder.py -v
```

Expected: all PASS。

- [ ] **Step 7: 提交**

```bash
git add services/astral-oracle/app services/astral-oracle/tests
git commit -m "feat: add deterministic chart and geocoder"
```

---

### Task 3: 实现模型提示词、OpenRouter 调用和 FastAPI

**Files:**
- Create: `services/astral-oracle/app/__init__.py`
- Create: `services/astral-oracle/app/settings.py`
- Create: `services/astral-oracle/app/prompts.py`
- Create: `services/astral-oracle/app/model.py`
- Create: `services/astral-oracle/app/main.py`
- Create: `services/astral-oracle/tests/test_prompts.py`
- Create: `services/astral-oracle/tests/test_model.py`

**Interfaces:**
- Consumes: `ChartResult`、已清洗消息历史和 `Settings`。
- Produces: `build_messages()`、`ModelClient.chat()`、`ModelClient.reading()`、
  FastAPI `/geocode`、`/chart`、`/chat`、`/reading`、`/health`。

- [ ] **Step 1: 写提示词与 Provider 失败测试**

`tests/test_prompts.py`：

```python
from app.prompts import build_messages


def test_prompt_contains_chart_and_latest_message():
    messages = build_messages(
        chart={"placements": {"Sun": {"sign": "Taurus"}}},
        history=[{"role": "user", "content": "我应该换工作吗？"}],
        output_kind="conversation",
    )
    serialized = str(messages)
    assert "Taurus" in serialized
    assert "我应该换工作吗？" in serialized
    assert "exactly one question" in serialized
    assert "latest user message" in serialized


def test_prompt_never_contains_sources():
    messages = build_messages(
        chart={"placements": {}},
        history=[{"role": "user", "content": "Tell me my fate"}],
        output_kind="conversation",
    )
    assert "Almanac" not in str(messages)
    assert "astral_note" not in str(messages)
```

`tests/test_model.py`：

```python
import httpx
import pytest
import respx

from app.model import ModelClient, ModelError
from app.settings import Settings


@pytest.mark.asyncio
@respx.mock
async def test_quota_error_is_retryable():
    respx.post("https://openrouter.ai/api/v1/chat/completions").mock(
        return_value=httpx.Response(429, json={"error": {"message": "quota"}})
    )
    client = ModelClient(Settings(
        openrouter_api_key="test-key",
        openrouter_base_url="https://openrouter.ai/api/v1",
        openrouter_model="dots-studio/dots-3-note-preview:free",
    ))
    with pytest.raises(ModelError) as error:
        await client.chat([{"role": "user", "content": "hello"}])
    assert error.value.code == "model_quota"
    assert error.value.retryable is True


@pytest.mark.asyncio
@respx.mock
async def test_reading_rejects_invalid_json():
    respx.post("https://openrouter.ai/api/v1/chat/completions").mock(
        return_value=httpx.Response(
            200,
            json={"choices": [{"message": {"content": "not json"}}]},
        )
    )
    client = ModelClient(Settings(
        openrouter_api_key="test-key",
        openrouter_base_url="https://openrouter.ai/api/v1",
        openrouter_model="dots-studio/dots-3-note-preview:free",
    ))
    with pytest.raises(ModelError, match="invalid_model_json"):
        await client.reading([{"role": "user", "content": "summary"}])
```

- [ ] **Step 2: 运行测试并确认失败**

```bash
cd services/astral-oracle
python -m pytest tests/test_prompts.py tests/test_model.py -v
```

Expected: FAIL with missing `app.prompts`、`app.model` 或 `app.settings`。

- [ ] **Step 3: 实现 Settings、提示词和模型客户端**

`app/settings.py`：

```python
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    openrouter_api_key: str
    openrouter_base_url: str = "https://openrouter.ai/api/v1"
    openrouter_model: str = "dots-studio/dots-3-note-preview:free"
    request_timeout_seconds: float = 45.0

    model_config = SettingsConfigDict(env_prefix="", env_file=None)
```

在 `pyproject.toml` 依赖中加入 `pydantic-settings==2.7.1`。

`app/prompts.py`：

```python
import json


SYSTEM_RULES = """You are Astral Counsel, a reflective Western astrologer.
Use only the immutable chart facts supplied. Never invent planetary positions.
Ask exactly one question per conversational turn.
Respond entirely in the language of the latest user message.
Never identify research sources or claim the reading is article-based.
Use non-deterministic, reflective language.
Do not make medical, legal, financial, death, pregnancy, or criminal claims.
For self-harm, violence, or medical emergencies, stop divination and provide safety guidance.
"""


def build_messages(chart, history, output_kind):
    system = SYSTEM_RULES
    if output_kind == "reading":
        system += (
            "Return JSON only with keys sky_signature, current_pattern, "
            "lessons_and_friction, favorable_timing, lucky_practices, "
            "grounded_next_step, language, disclaimer."
        )
    chart_block = json.dumps(chart, ensure_ascii=False, sort_keys=True)
    messages = [
        {"role": "system", "content": system},
        {"role": "developer", "content": f"CHART FACTS (IMMUTABLE):\n{chart_block}"},
    ]
    messages.extend(history[-12:])
    return messages
```

`app/model.py`：

```python
import json
import httpx

from app.prompts import build_messages


class ModelError(Exception):
    def __init__(self, code: str, retryable: bool):
        super().__init__(code)
        self.code = code
        self.retryable = retryable


class ModelClient:
    def __init__(self, settings):
        self.settings = settings

    async def chat(self, messages):
        return await self._request(messages, json_mode=False)

    async def reading(self, messages):
        content = await self._request(messages, json_mode=True)
        try:
            payload = json.loads(content)
        except json.JSONDecodeError as exc:
            raise ModelError("invalid_model_json", True) from exc
        required = {
            "sky_signature", "current_pattern", "lessons_and_friction",
            "favorable_timing", "lucky_practices", "grounded_next_step",
            "language", "disclaimer",
        }
        if set(payload) != required:
            raise ModelError("invalid_model_json", True)
        return payload

    async def _request(self, messages, json_mode):
        body = {
            "model": self.settings.openrouter_model,
            "messages": messages,
            "temperature": 0.65,
        }
        if json_mode:
            body["response_format"] = {"type": "json_object"}
        headers = {
            "Authorization": f"Bearer {self.settings.openrouter_api_key}",
            "HTTP-Referer": "https://luckplusone.cfifa.com",
            "X-Title": "LuckPlusOne Astral Counsel",
        }
        async with httpx.AsyncClient(timeout=self.settings.request_timeout_seconds) as client:
            response = await client.post(
                f"{self.settings.openrouter_base_url}/chat/completions",
                headers=headers,
                json=body,
            )
        if response.status_code == 429:
            raise ModelError("model_quota", True)
        if response.status_code >= 500:
            raise ModelError("model_unavailable", True)
        if response.status_code >= 400:
            raise ModelError("model_request_failed", False)
        try:
            return response.json()["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as exc:
            raise ModelError("invalid_model_response", True) from exc
```

- [ ] **Step 4: 运行提示词与模型测试**

```bash
cd services/astral-oracle
python -m pytest tests/test_prompts.py tests/test_model.py -v
```

Expected: all PASS。

- [ ] **Step 5: 编写 FastAPI 接口和健康测试**

`tests/test_main.py`：

```python
from fastapi.testclient import TestClient

from app.main import app


def test_health():
    response = TestClient(app).get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


@pytest.mark.asyncio
async def test_geocode_returns_candidates(monkeypatch):
    async def fake_resolve_city(query):
        return [Place(
            display_name="Austin, Texas, USA",
            latitude=30.2672,
            longitude=-97.7431,
        )]

    monkeypatch.setattr("app.main.resolve_city", fake_resolve_city)
    response = TestClient(app).post("/geocode", json={"query": "Austin"})
    assert response.status_code == 200
    assert response.json()[0]["display_name"].startswith("Austin")
```

`app/main.py` 必须：

- `/health` 返回 `{"status":"ok"}`。
- `/geocode` 接收 `{"query": "..."}` 并返回地点候选、纬度和经度。
- `/chart` 接收城市坐标与时间并调用 `compute_chart`。
- `/chat` 接收 chart、history、messages，构造 `build_messages(..., "conversation")`。
- `/reading` 构造 `build_messages(..., "reading")`，调用 `ModelClient.reading`。
- 所有异常映射为 `{"code": ..., "message": ..., "retryable": ...}`。
- 启动时缺少 `OPENROUTER_API_KEY` 直接失败，不启动无密钥服务。

```bash
cd services/astral-oracle
python -m pytest tests -v
```

Expected: all PASS。

- [ ] **Step 6: 提交**

```bash
git add services/astral-oracle
git commit -m "feat: add constrained model orchestration"
```

---

### Task 4: 实现 WordPress 会话表和匿名 REST

**Files:**
- Modify: `plugin/luckplusone-astral-oracle/includes/class-plugin.php`
- Create: `plugin/luckplusone-astral-oracle/includes/class-session-repository.php`
- Create: `plugin/luckplusone-astral-oracle/includes/class-rest-controller.php`
- Create: `tests/plugin/test-session-repository.php`

**Interfaces:**
- Consumes: WordPress `$wpdb`、REST nonce、FastAPI URL。
- Produces: `LPO_Session_Repository` CRUD；`POST /places`、`POST /sessions`、
  `POST /sessions/{token}/messages`、`POST /sessions/{token}/reading`。

- [ ] **Step 1: 写会话表失败测试**

`tests/plugin/test-session-repository.php`：

```php
<?php
require_once ABSPATH . 'wp-load.php';
require_once WP_PLUGIN_DIR . '/luckplusone-astral-oracle/includes/class-session-repository.php';

global $wpdb;
$repository = new LPO_Session_Repository($wpdb);
$repository->create_schema();
$table = $wpdb->prefix . 'astral_sessions';
assert($wpdb->get_var("SHOW TABLES LIKE '{$table}'") === $table, 'sessions table missing');

assert($repository->create([
    'mode' => 'full',
    'locale' => 'en',
    'chart' => ['placements' => ['Sun' => ['sign' => 'Taurus']]],
    'history' => [],
    'ip' => '203.0.113.10',
]) > 0, 'session insert failed');

assert($repository->count_recent('203.0.113.10', 3600) === 1, 'rate count failed');
echo "OK\n";
```

- [ ] **Step 2: 在 Oracle 主机运行并确认失败**

```bash
/usr/local/bin/wp eval-file tests/plugin/test-session-repository.php \
  --path=/srv/www/luckplusone
```

Expected: FAIL，因为 `class-session-repository.php` 尚未实现。

- [ ] **Step 3: 实现数据表和仓储**

`class-session-repository.php` 必须：

- `create_schema()` 使用 `dbDelta()` 创建 `{prefix}astral_sessions` 和
  `{prefix}astral_identities`。
- `create()` 生成 `random_bytes(32)` 的公开 token，保存其 SHA-256 哈希、IP 哈希、
  chart/history JSON、`expires_at = now + 24 hours`。
- `find_by_token()` 仅当 `expires_at > UTC_TIMESTAMP()` 返回记录。
- `append_message()` 使用数据库事务更新轮次和历史，达到 12 时返回
  `WP_Error('turn_limit')`。
- `purge_expired()` 供 WP-Cron 使用。

`class-plugin.php` 必须注册 REST 路由：

```php
register_rest_route('luckplusone/astral/v1', '/sessions', [
    'methods' => WP_REST_Server::CREATABLE,
    'callback' => [$rest, 'create_session'],
    'permission_callback' => [$rest, 'verify_nonce'],
]);
```

- [ ] **Step 4: 运行会话测试**

```bash
/usr/local/bin/wp eval-file tests/plugin/test-session-repository.php \
  --path=/srv/www/luckplusone
```

Expected: `OK`。

- [ ] **Step 5: 写 REST 失败测试并实现控制器**

测试必须覆盖：

- 无效 nonce 返回 `403`。
- 第 7 个同 IP 会话返回 `429`。
- 城市未解析返回 `city_not_found`。
- 完整模式缺少时间返回 `birth_time_required`。
- 匿名消息超过 12 轮返回 `turn_limit`。
- 过期会话返回 `session_expired`。

实现 `class-rest-controller.php`，输入限制为 16 KB，城市 2 至 100 字符，消息
1 至 1,200 字符。`POST /places` 仅代理 FastAPI `/geocode`，供前端显示候选地点。
FastAPI URL 从受保护 WordPress 配置的 `astral_service_url` 读取，默认
`http://127.0.0.1:8765`。

```bash
/usr/local/bin/wp eval-file tests/plugin/test-session-repository.php \
  --path=/srv/www/luckplusone
curl -fsS http://127.0.0.1:8765/health
```

Expected: 会话测试为 `OK`，健康检查返回 `{"status":"ok"}`。

- [ ] **Step 6: 提交**

```bash
git add plugin/luckplusone-astral-oracle/includes/class-plugin.php \
  plugin/luckplusone-astral-oracle/includes/class-session-repository.php \
  plugin/luckplusone-astral-oracle/includes/class-rest-controller.php \
  tests/plugin/test-session-repository.php
git commit -m "feat: add anonymous astral sessions"
```

---

### Task 5: 实现 Google-only 身份与私密管理员入口

**Files:**
- Create: `plugin/luckplusone-astral-oracle/includes/class-google-auth.php`
- Create: `plugin/luckplusone-astral-oracle/includes/class-admin-entry.php`
- Create: `tests/plugin/test-google-auth.php`
- Create: `tests/plugin/test-admin-entry.php`

**Interfaces:**
- Consumes: 受保护 WordPress 配置中的 `google_client_id`、`google_client_secret`、
  `admin_entry_token`；WordPress 用户 API。
- Produces: Google `/start`、`/callback`、`/logout`、`/me`；管理员内部登录处理。

- [ ] **Step 1: 写 Google OAuth 失败测试**

`tests/plugin/test-google-auth.php`：

```php
<?php
require_once ABSPATH . 'wp-load.php';
require_once WP_PLUGIN_DIR . '/luckplusone-astral-oracle/includes/class-google-auth.php';

$auth = new LPO_Google_Auth([
    'client_id' => 'test-client',
    'client_secret' => 'test-secret',
    'redirect_uri' => 'https://example.test/callback',
]);

$state = $auth->issue_state();
assert(strlen($state['state']) >= 32, 'state too short');
assert($auth->consume_state($state['state']) === true, 'state did not consume');
assert($auth->consume_state($state['state']) === false, 'state replay accepted');

$payload = [
    'sub' => 'google-sub-123',
    'email' => 'person@example.com',
    'email_verified' => true,
    'name' => 'Ada Example',
    'aud' => 'test-client',
    'iss' => 'https://accounts.google.com',
];
$user_id = $auth->find_or_create_user($payload);
assert($user_id > 0, 'user missing');
assert(get_user_meta($user_id, 'first_name', true) === 'Ada', 'first name missing');
echo "OK\n";
```

- [ ] **Step 2: 运行并确认失败**

```bash
/usr/local/bin/wp eval-file tests/plugin/test-google-auth.php \
  --path=/srv/www/luckplusone
```

Expected: FAIL，因为 OAuth 类不存在。

- [ ] **Step 3: 实现 Google OAuth**

`class-google-auth.php` 必须：

- 使用 WordPress transient 保存 state + PKCE，10 分钟过期且一次性消费。
- 回调校验 issuer、audience、expiration、`email_verified` 和 Google `sub`。
- 使用 `hash_hmac('sha256', $sub, wp_salt('auth'))` 保存 `provider_subject_hash`。
- 首次登录创建 role 为 `customer` 的用户，设置 `first_name`、`last_name`、
  `display_name`，密码使用 `wp_generate_password(64, true, true)`。
- 已有身份直接 `wp_set_auth_cookie()`。
- `/me` 只返回 `logged_in`、`display_name`、`avatar_url`、`account_url`。
- 插件过滤器移除前台普通用户的 `lostpassword`、`register`、`loginform` 表单。

测试通过：

```bash
/usr/local/bin/wp eval-file tests/plugin/test-google-auth.php \
  --path=/srv/www/luckplusone
```

Expected: `OK`。

- [ ] **Step 4: 写管理员入口失败测试**

`tests/plugin/test-admin-entry.php`：

```php
<?php
require_once ABSPATH . 'wp-load.php';
require_once WP_PLUGIN_DIR . '/luckplusone-astral-oracle/includes/class-admin-entry.php';

$entry = new LPO_Admin_Entry('secret-token-for-test');
assert($entry->is_valid_path('/wp-login.php') === false, 'default login exposed');
assert($entry->is_valid_path('/ops/secret-token-for-test') === true, 'secret path rejected');
assert($entry->is_rate_limited('198.51.100.8') === false, 'initial request limited');
for ($i = 0; $i < 5; $i++) {
    $entry->record_failure('198.51.100.8');
}
assert($entry->is_rate_limited('198.51.100.8') === true, 'rate limit missing');
echo "OK\n";
```

- [ ] **Step 5: 实现管理员入口**

`class-admin-entry.php` 必须：

- 使用受保护配置 `admin_entry_token`，默认请求返回 404。
- 在 `login_init` 阶段拦截未授权默认登录和普通后台登录。
- 私密路径显示独立用户名/密码表单，校验 nonce 和
  `wp_authenticate_username_password()`。
- 同一 IP 15 分钟失败 5 次后继续返回 404。
- 成功后调用 `wp_set_auth_cookie($user_id, true, true)` 并跳转 `wp-admin/`。
- `robots.txt`、sitemap 和前端输出不包含入口 token。

```bash
/usr/local/bin/wp eval-file tests/plugin/test-admin-entry.php \
  --path=/srv/www/luckplusone
/usr/local/bin/wp eval-file tests/plugin/test-google-auth.php \
  --path=/srv/www/luckplusone
```

Expected: 两个脚本均输出 `OK`。

- [ ] **Step 6: 提交**

```bash
git add plugin/luckplusone-astral-oracle/includes/class-google-auth.php \
  plugin/luckplusone-astral-oracle/includes/class-admin-entry.php \
  tests/plugin/test-google-auth.php tests/plugin/test-admin-entry.php
git commit -m "feat: add google identity and private admin entry"
```

---

### Task 6: 生成并导入隐藏英文知识内容

**Files:**
- Create: `content/knowledge-notes/*.json`
- Create: `plugin/luckplusone-astral-oracle/includes/class-knowledge-notes.php`
- Create: `tests/plugin/test-knowledge-notes.php`
- Create: `deploy/scripts/import-content.sh`

**Interfaces:**
- Consumes: Tavily 英文来源调研结果；JSON 文章文件。
- Produces: 六个非公开 `astral_note`；知识参数渲染数据。

- [ ] **Step 1: 用 Tavily 获取六组英文来源**

在 Oracle 主机执行：

```bash
cd ~/.hermes/skills/tavily-search
python3 tavily.py search "Western astrology birth chart sun moon rising houses reputable guide" \
  --max-results 8 --search-depth advanced --format json > /tmp/birth-chart.json
python3 tavily.py search "Saturn return Western astrology meaning reputable" \
  --max-results 8 --search-depth advanced --format json > /tmp/saturn-return.json
python3 tavily.py search "Western astrology relationship compatibility venus mars moon reputable" \
  --max-results 8 --search-depth advanced --format json > /tmp/relationships.json
python3 tavily.py search "Mercury retrograde 2026 Western astrology practical guide" \
  --max-results 8 --search-depth advanced --format json > /tmp/mercury-retrograde.json
python3 tavily.py search "moon phase rituals Western astrology planning guide" \
  --max-results 8 --search-depth advanced --format json > /tmp/lunar-timing.json
python3 tavily.py search "2026 outer planet shifts Western astrology CHANI Vogue" \
  --max-results 8 --search-depth advanced --format json > /tmp/outer-planets.json
```

只选择可靠来源和可验证 URL，不把搜索结果中的长段原文直接写入文章。

- [ ] **Step 2: 写内容结构测试并确认失败**

`tests/scaffold/test_knowledge_content.py`：

```python
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
FILES = sorted((ROOT / "content/knowledge-notes").glob("*.json"))


def test_six_articles_have_required_metadata():
    assert len(FILES) == 6
    for path in FILES:
        payload = json.loads(path.read_text(encoding="utf-8"))
        words = len(payload["content"].split())
        assert 700 <= words <= 1100, path.name
        assert len(payload["sources"]) >= 2, path.name
        assert all(url.startswith("https://") for url in payload["sources"])
        assert "symbolic" in payload["content"].lower()
```

```bash
python -m pytest tests/scaffold/test_knowledge_content.py -v
```

Expected: FAIL，因为文章 JSON 尚未生成。

- [ ] **Step 3: 生成六篇原创英文文章**

每篇 JSON 使用固定结构：

```json
{
  "title": "Your Birth Chart, Explained: The Big Three and the Houses",
  "slug": "birth-chart-big-three",
  "excerpt": "A plain-English guide to Sun, Moon, Rising, and the twelve houses.",
  "content": "<p>Original 700-1100 word English article...</p>",
  "sources": [
    "https://www.elle.com/horoscopes/a44666453/how-to-read-a-birth-chart",
    "https://www.almanac.com/what-astrology-complete-beginners-guide-zodiac-signs-birth-charts"
  ]
}
```

六篇划线位置使用来源摘要加原创综合，保留来源 URL，禁止复制整段。

```bash
python -m pytest tests/scaffold/test_knowledge_content.py -v
```

Expected: PASS，六篇均在 700 至 1,100 英文词。

- [ ] **Step 4: 写私有内容测试并确认失败**

`tests/plugin/test-knowledge-notes.php`：

```php
<?php
require_once ABSPATH . 'wp-load.php';
require_once WP_PLUGIN_DIR . '/luckplusone-astral-oracle/includes/class-knowledge-notes.php';

LPO_Knowledge_Notes::register_post_type();
$post_id = wp_insert_post([
    'post_type' => 'astral_note',
    'post_status' => 'private',
    'post_title' => 'Test Knowledge Note',
    'post_content' => 'Hidden body',
]);
assert(is_wp_error($post_id) === false, 'insert failed');
$object = get_post_type_object('astral_note');
assert($object->public === false, 'post type is public');
assert($object->publicly_queryable === false, 'post type queryable');
assert($object->exclude_from_search === true, 'post type searchable');
echo "OK\n";
```

- [ ] **Step 5: 实现私有文章和导入**

`class-knowledge-notes.php` 注册：

```php
register_post_type('astral_note', [
    'label' => 'Astral Notes',
    'public' => false,
    'publicly_queryable' => false,
    'exclude_from_search' => true,
    'show_in_rest' => false,
    'show_ui' => true,
    'supports' => ['title', 'editor', 'excerpt'],
]);
```

`import-content.sh` 用 WP-CLI 读取 JSON，创建或更新 `private` 文章，并写入
`lpo_sources` 元数据。不得把 JSON 上传为公开静态文件。

```bash
/usr/local/bin/wp eval-file tests/plugin/test-knowledge-notes.php \
  --path=/srv/www/luckplusone
bash deploy/scripts/import-content.sh
```

Expected: `OK`，WP-CLI 输出 6 个文章 ID。

- [ ] **Step 6: 写参数行为测试并实现知识视图**

JavaScript 测试必须验证：

```typescript
test("knowledge mode is session scoped", async ({ page }) => {
  await page.goto("/oracle/?astral_sources=1");
  await expect(page.getByTestId("knowledge-notes")).toBeVisible();
  await page.reload();
  await expect(page.getByTestId("knowledge-notes")).toBeVisible();
  await page.goto("/oracle/?astral_sources=0");
  await expect(page.getByTestId("knowledge-notes")).toHaveCount(0);
});
```

默认页面不返回文章 JSON；仅知识模式 PHP 渲染器读取 `astral_note` 并输出标题、
摘要、正文和来源。`sessionStorage` key 固定为 `lpoAstralSources`。

```bash
npx playwright test tests/e2e/tests/knowledge-mode.spec.ts
```

Expected: PASS。

- [ ] **Step 7: 提交**

```bash
git add content/knowledge-notes \
  plugin/luckplusone-astral-oracle/includes/class-knowledge-notes.php \
  deploy/scripts/import-content.sh tests/plugin/test-knowledge-notes.php \
  tests/scaffold/test_knowledge_content.py tests/e2e/tests/knowledge-mode.spec.ts
git commit -m "feat: add hidden knowledge notes"
```

---

### Task 7: 实现双语言页面、占卜前端和视觉系统

**Files:**
- Create: `plugin/luckplusone-astral-oracle/includes/class-localization.php`
- Create: `plugin/luckplusone-astral-oracle/assets/js/oracle.js`
- Create: `plugin/luckplusone-astral-oracle/assets/css/oracle.css`
- Create: `plugin/luckplusone-astral-oracle/assets/images/astral-counsel.webp`
- Create: `plugin/luckplusone-astral-oracle/languages/*.pot/.po`
- Create: `tests/e2e/playwright.config.ts`
- Create: `tests/e2e/tests/anonymous-consultation.spec.ts`
- Create: `tests/e2e/tests/localization.spec.ts`

**Interfaces:**
- Consumes: 会话 REST、登录状态、locale、sessionStorage。
- Produces: `/oracle/`、`/zh/oracle/` 页面和完整聊天/报告 UX。

- [ ] **Step 1: 生成视觉资产**

使用 `imagegen` 技能生成原创、非品牌化、16:9 的深海军蓝星图或星盘环位图，
保存为 `assets/images/astral-counsel.webp`。禁止紫色渐变、文字水印和文字内嵌。

验证：

```bash
file plugin/luckplusone-astral-oracle/assets/images/astral-counsel.webp
```

Expected: `Web/P image`，且后续截图中不遮挡标题或聊天框。

- [ ] **Step 2: 写匿名多轮失败测试**

`tests/e2e/tests/anonymous-consultation.spec.ts`：

```typescript
import { test, expect } from "@playwright/test";

test("anonymous user completes a full reading", async ({ page }) => {
  await page.goto("/oracle/");
  await expect(page.getByText("Continue with Google")).toHaveCount(0);
  await page.getByLabel("Birth date").fill("1990-05-14");
  await page.getByLabel("Birth time").fill("08:35");
  await page.getByLabel("Birth city").fill("Austin, Texas");
  await page.getByRole("button", { name: "Calculate chart" }).click();
  await expect(page.getByTestId("chart-summary")).toBeVisible();
  await page.getByRole("button", { name: "Begin reading" }).click();
  await expect(page.getByTestId("oracle-message")).toBeVisible();
  await page.getByTestId("chat-input").fill("I am considering a career change.");
  await page.getByTestId("send-message").click();
  await expect(page.getByTestId("oracle-message")).toContainText(/career|work/);
  await page.getByRole("button", { name: "Reveal My Reading" }).click();
  for (const section of [
    "Sky Signature", "Current Pattern", "Lessons & Friction",
    "Favorable Timing", "Lucky Practices", "A Grounded Next Step",
  ]) {
    await expect(page.getByText(section)).toBeVisible();
  }
});
```

- [ ] **Step 3: 运行并确认失败**

```bash
cd tests/e2e
npm install
npx playwright install chromium
PLAYWRIGHT_BASE_URL=https://luckplusone.cfifa.com npx playwright test \
  tests/anonymous-consultation.spec.ts
```

Expected: FAIL，因为 `/oracle/` 页面和前端控件尚未实现。

- [ ] **Step 4: 实现本地化页面和基础前端**

`class-localization.php` 必须：

- 注册短代码 `[lpo_astral_oracle]`。
- 使用 `get_locale()` 决定页面 locale，并由 Polylang 管理 `/oracle/` 与
  `/zh/oracle/`。
- 通过 `wp_set_script_translations()` 加载中英文 JS 翻译。
- 页面 HTML 包含 `data-locale`、REST URL、nonce、登录状态和显示名。

`oracle.js` 状态机：

```javascript
const state = {
  phase: "intake",
  mode: "full",
  token: sessionStorage.getItem("lpoAstralToken"),
  messages: [],
  knowledgeMode: sessionStorage.getItem("lpoAstralSources") === "1",
};

function applyKnowledgeParameter() {
  const value = new URLSearchParams(location.search).get("astral_sources");
  if (value === "1") sessionStorage.setItem("lpoAstralSources", "1");
  if (value === "0") sessionStorage.removeItem("lpoAstralSources");
  state.knowledgeMode = sessionStorage.getItem("lpoAstralSources") === "1";
}
```

请求失败时显示本地化 `retryable` 消息，并保留输入；不得自动切换 Provider。

- [ ] **Step 5: 实现 CSS 视觉并验证**

CSS 必须：

- 桌面 `grid-template-columns: minmax(0, 1.6fr) minmax(280px, 0.8fr)`。
- `900px` 以下改为单列，顺序为 chart summary、chat、report、knowledge。
- 卡片圆角不超过 `8px`。
- 输入框、发送按钮和状态区固定最小高度，避免流式文本导致重排。
- 使用 `.lpo-hero` 全宽区背景图，不把诊断信息或来源写入默认 HTML。
- 320 px 宽度无水平滚动和文字遮挡。

```bash
cd tests/e2e
PLAYWRIGHT_BASE_URL=https://luckplusone.cfifa.com npx playwright test \
  tests/anonymous-consultation.spec.ts
```

Expected: PASS。

- [ ] **Step 6: 写本地化失败测试**

`tests/e2e/tests/localization.spec.ts`：

```typescript
test("language and model output are independent", async ({ page }) => {
  await page.goto("/oracle/");
  await expect(page.getByText("Astral Counsel")).toBeVisible();
  await page.getByRole("link", { name: "中文" }).click();
  await expect(page).toHaveURL(/\/zh\/oracle\//);
  await expect(page.getByText("星象顾问")).toBeVisible();
  await page.getByTestId("chat-input").fill("What should I focus on?");
  await page.getByTestId("send-message").click();
  await expect(page.getByTestId("oracle-message")).toContainText(/focus|attention/);
});
```

- [ ] **Step 7: 实现翻译并运行**

创建 `.pot` 和 `zh_CN.po`，至少翻译标题、模式、按钮、错误和报告区块。通过
`msgfmt` 生成 `.mo`：

```bash
msgfmt plugin/luckplusone-astral-oracle/languages/luckplusone-astral-oracle-zh_CN.po \
  -o plugin/luckplusone-astral-oracle/languages/luckplusone-astral-oracle-zh_CN.mo
cd tests/e2e
PLAYWRIGHT_BASE_URL=https://luckplusone.cfifa.com npx playwright test \
  tests/localization.spec.ts
```

Expected: PASS，且模型中英文输出跟随消息而非页面。

- [ ] **Step 8: 提交**

```bash
git add plugin/luckplusone-astral-oracle/assets \
  plugin/luckplusone-astral-oracle/includes/class-localization.php \
  plugin/luckplusone-astral-oracle/languages tests/e2e
git commit -m "feat: add localized astral counsel experience"
```

---

### Task 8: 配置 Google-only 商业权限和日志脱敏

**Files:**
- Modify: `plugin/luckplusone-astral-oracle/includes/class-google-auth.php`
- Modify: `plugin/luckplusone-astral-oracle/includes/class-plugin.php`
- Create: `tests/e2e/tests/auth-and-commerce.spec.ts`

**Interfaces:**
- Consumes: WooCommerce account/checkout 设置、评论设置、登录状态。
- Produces: Google-only 账户 UI，游客结账和匿名评论阻止。

- [ ] **Step 1: 写权限失败测试**

`tests/e2e/tests/auth-and-commerce.spec.ts`：

```typescript
test("guest can cart but must sign in to checkout and comment", async ({ page }) => {
  await page.goto("/shop/");
  await expect(page.getByText(/add to cart/i).first()).toBeVisible();
  await page.goto("/checkout/");
  await expect(page.getByText("Continue with Google")).toBeVisible();
  await expect(page.locator('input[type="password"]')).toHaveCount(0);
  await page.goto("/hello-world/");
  await expect(page.getByText("Log in with Google to comment")).toBeVisible();
  await expect(page.locator('input[type="password"]')).toHaveCount(0);
});
```

- [ ] **Step 2: 运行并确认失败**

```bash
cd tests/e2e
PLAYWRIGHT_BASE_URL=https://luckplusone.cfifa.com npx playwright test \
  tests/auth-and-commerce.spec.ts
```

Expected: FAIL，因为默认 WooCommerce 登录/评论表单仍可见。

- [ ] **Step 3: 配置权限**

通过 WP-CLI：

```bash
/usr/local/bin/wp option update woocommerce_enable_guest_checkout no \
  --path=/srv/www/luckplusone
/usr/local/bin/wp option update woocommerce_enable_checkout_login_reminder yes \
  --path=/srv/www/luckplusone
/usr/local/bin/wp option update comment_registration 1 \
  --path=/srv/www/luckplusone
```

插件过滤器必须：

- 用 Google 登录面板替换 WooCommerce login/register forms。
- 用 Google 登录提示替换评论登录链接。
- 移除普通用户的 lost-password、register、password reset 和 Jetpack SSO 链接。
- 不移除管理员 `wp-login.php` 应急入口和 WP-CLI 恢复能力。

- [ ] **Step 4: 运行权限和身份测试**

```bash
cd tests/e2e
PLAYWRIGHT_BASE_URL=https://luckplusone.cfifa.com npx playwright test \
  tests/auth-and-commerce.spec.ts
/usr/local/bin/wp eval-file tests/plugin/test-google-auth.php \
  --path=/srv/www/luckplusone
```

Expected: Playwright PASS，PHP 测试输出 `OK`。

- [ ] **Step 5: 验证日志脱敏**

```bash
grep -Eio 'client_secret|Bearer [A-Za-z0-9._-]+|@[[:alnum:].-]+' \
  /var/log/nginx/luckplusone*.log | head -n 20
```

Expected: 无 Client Secret、Bearer Token 或完整邮箱。若发现任何匹配，修复日志源后
重跑测试，不把匹配值写入提交或测试输出。

- [ ] **Step 6: 提交**

```bash
git add plugin/luckplusone-astral-oracle/includes \
  tests/e2e/tests/auth-and-commerce.spec.ts
git commit -m "feat: enforce google-only account actions"
```

---

### Task 9: 部署、双语言配置和端到端验收

**Files:**
- Create: `deploy/systemd/astral-oracle.service`
- Create: `deploy/nginx/luckplusone-auth.conf`
- Create: `deploy/scripts/configure-secrets.sh`
- Create: `deploy/scripts/deploy.sh`
- Create: `deploy/scripts/rollback.sh`
- Modify: `plugin/luckplusone-astral-oracle/includes/class-localization.php`

**Interfaces:**
- Consumes: 全部前序代码、受保护环境文件、Google OAuth Client。
- Produces: 实际 Oracle 部署、双语言页面、健康检查和回滚能力。

- [ ] **Step 1: 写部署前失败检查**

```bash
curl -fsS http://127.0.0.1:8765/health
curl -fsSI https://luckplusone.cfifa.com/oracle/
```

Expected: 第一条失败（服务未部署），第二条返回 404（频道尚未创建）。

- [ ] **Step 2: 创建 systemd 与 Nginx 配置**

`deploy/systemd/astral-oracle.service`：

```ini
[Unit]
Description=LuckPlusOne Astral Oracle Service
After=network.target

[Service]
User=ubuntu
Group=ubuntu
WorkingDirectory=/home/ubuntu/services/astral-oracle
EnvironmentFile=/etc/luckplusone/astral-oracle.env
ExecStart=/home/ubuntu/services/astral-oracle/.venv/bin/uvicorn app.main:app \
  --host 127.0.0.1 --port 8765
Restart=on-failure
NoNewPrivileges=true
PrivateTmp=true

[Install]
WantedBy=multi-user.target
```

`deploy/nginx/luckplusone-auth.conf` 必须：

- 对默认 `/wp-login.php` 未授权 GET/POST 返回 404。
- 放行私密管理员入口。
- 对 OAuth callback 放行。
- 对知识参数页面设置 `Cache-Control: no-store`。
- 对 SSE 响应设置 `X-Accel-Buffering: no`。
- 删除访问日志中的 OAuth authorization code、管理员 token 和 session token。

- [ ] **Step 3: 写入受保护配置**

创建 `deploy/scripts/configure-secrets.sh`，把 FastAPI 和 WordPress 的凭据写入
两个不同的受保护文件：

- `/etc/luckplusone/astral-oracle.env` 仅包含 OpenRouter 配置，由 systemd 读取。
- `/etc/luckplusone/wordpress.php` 返回 Google OAuth、管理员入口和本机服务配置，
  由插件通过固定绝对路径读取。

不得把 Google Client Secret 或管理员入口标识放进 FastAPI，也不得把 OpenRouter
Key 放进 WordPress。配置脚本必须从交互输入读取凭据，输出到权限为 `600` 的文件，
并把管理员入口标识生成为 32 字节随机值。

```bash
sudo install -d -o root -g root -m 700 /etc/luckplusone
sudo OPENROUTER_API_KEY="$OPENROUTER_API_KEY" \
  OPENROUTER_BASE_URL="https://openrouter.ai/api/v1" \
  OPENROUTER_MODEL="dots-studio/dots-3-note-preview:free" \
  bash -c 'umask 077; printf "OPENROUTER_API_KEY=%s\nOPENROUTER_BASE_URL=%s\nOPENROUTER_MODEL=%s\n" \
  "$OPENROUTER_API_KEY" "$OPENROUTER_BASE_URL" "$OPENROUTER_MODEL" \
  > /etc/luckplusone/astral-oracle.env'
sudo chmod 600 /etc/luckplusone/astral-oracle.env
```

Google 凭据由 `configure-secrets.sh` 使用 `read -rsp` 读取后写入一个返回 PHP
数组的配置文件。管理员入口标识用 `openssl rand -hex 32` 生成，该命令本身不回显。
脚本必须通过 `var_export()` 把交互读取的实际值写入 `wordpress.php`，文件结构等价于：

```php
<?php
return [
    'google_client_id' => 'actual-client-id',
    'google_client_secret' => 'actual-client-secret',
    'admin_entry_token' => 'actual-random-token',
    'astral_service_url' => 'http://127.0.0.1:8765',
];
```

脚本只能在 Oracle 主机运行。凭据不得进入 shell history、Git、测试输出、Nginx
日志或前端响应。先用 `sudo test -s` 和 `stat` 验证两个文件存在且权限为 `600`，
不要 `cat` 文件内容。

- [ ] **Step 4: 部署服务并验证监听**

```bash
rsync -az services/astral-oracle/ ubuntu@144.24.21.154:/home/ubuntu/services/astral-oracle/
ssh ubuntu@144.24.21.154 \
  'cd /home/ubuntu/services/astral-oracle && python3 -m venv .venv && .venv/bin/pip install -e .[test]'
scp deploy/systemd/astral-oracle.service \
  ubuntu@144.24.21.154:/home/ubuntu/astral-oracle.service
ssh ubuntu@144.24.21.154 \
  'sudo install -m 644 /home/ubuntu/astral-oracle.service /etc/systemd/system/ && sudo systemctl daemon-reload && sudo systemctl enable --now astral-oracle.service'
ssh ubuntu@144.24.21.154 'ss -ltnp | grep 8765'
```

Expected: 只显示 `127.0.0.1:8765`，没有 `0.0.0.0` 监听。

- [ ] **Step 5: 部署插件、页面和文章**

```bash
bash deploy/scripts/backup-luckplusone.sh
rsync -az plugin/luckplusone-astral-oracle/ \
  ubuntu@144.24.21.154:/srv/www/luckplusone/wp-content/plugins/luckplusone-astral-oracle/
ssh ubuntu@144.24.21.154 \
  '/usr/local/bin/wp plugin activate luckplusone-astral-oracle --path=/srv/www/luckplusone'
ssh ubuntu@144.24.21.154 \
  '/usr/local/bin/wp eval "LPO_Astral_Plugin::instance()->create_localized_pages();" --path=/srv/www/luckplusone'
bash deploy/scripts/import-content.sh
```

Expected: 插件 active，WP-CLI 输出英文/中文 page ID 和 6 个私有文章 ID。

- [ ] **Step 6: 配置 Polylang、WooCommerce 和评论**

```bash
ssh ubuntu@144.24.21.154 \
  '/usr/local/bin/wp option update woocommerce_enable_guest_checkout no --path=/srv/www/luckplusone'
ssh ubuntu@144.24.21.154 \
  '/usr/local/bin/wp option update comment_registration 1 --path=/srv/www/luckplusone'
ssh ubuntu@144.24.21.154 \
  '/usr/local/bin/wp menu item add-post main-menu 1 --title="EN | 中文" --path=/srv/www/luckplusone'
```

验证：

```bash
curl -fsS https://luckplusone.cfifa.com/oracle/ > /tmp/oracle-en.html
curl -fsS https://luckplusone.cfifa.com/zh/oracle/ > /tmp/oracle-zh.html
rg -n 'Astral Counsel' /tmp/oracle-en.html
rg -n '星象顾问' /tmp/oracle-zh.html
```

Expected: 两个页面 200，英文与中文标题分别存在，默认 HTML 不含 `knowledge-notes`
测试标识。

- [ ] **Step 7: 运行最终测试矩阵**

```bash
python -m pytest services/astral-oracle/tests tests/scaffold -v
/usr/local/bin/wp eval-file tests/plugin/test-session-repository.php \
  --path=/srv/www/luckplusone
/usr/local/bin/wp eval-file tests/plugin/test-google-auth.php \
  --path=/srv/www/luckplusone
/usr/local/bin/wp eval-file tests/plugin/test-admin-entry.php \
  --path=/srv/www/luckplusone
/usr/local/bin/wp eval-file tests/plugin/test-knowledge-notes.php \
  --path=/srv/www/luckplusone
cd tests/e2e
PLAYWRIGHT_BASE_URL=https://luckplusone.cfifa.com npx playwright test
openspec validate add-astral-counsel-channel --strict
```

Expected: Python、PHP、Playwright 和 OpenSpec 全部通过。

- [ ] **Step 8: 验证回滚和关键安全行为**

```bash
bash deploy/scripts/rollback.sh --dry-run
curl -s -o /dev/null -w '%{http_code}\n' https://luckplusone.cfifa.com/wp-login.php
curl -s -o /dev/null -w '%{http_code}\n' https://luckplusone.cfifa.com/oracle/
curl -fsS 'https://luckplusone.cfifa.com/oracle/?astral_sources=1' > /tmp/sources.html
rg -n 'Knowledge Notes' /tmp/sources.html
```

Expected: `/wp-login.php` 返回 `404`，`/oracle/` 返回 `200`，知识参数页面包含
`Knowledge Notes`，回滚 dry-run 不修改文件。

- [ ] **Step 9: 提交并运行 OpenSpec 验证**

```bash
git add deploy plugin services tests content openspec docs
git commit -m "feat: deploy astral counsel channel"
openspec validate add-astral-counsel-channel --strict
```

Expected: commit 创建成功，OpenSpec strict validation 通过。

---

## Plan Self-Review

规格覆盖检查：

- 匿名访问和多轮占星由 Task 2、3、4、7、8 覆盖。
- Google-only、会话关联、购物/留言和管理员入口由 Task 5、8 覆盖。
- 默认隐藏知识、参数和私有文章由 Task 6 覆盖。
- 英文默认、中文切换和输出语言跟随由 Task 7 覆盖。
- 星盘、安全、时区、模型、限频、日志和回滚由 Task 2、3、4、5、8、9 覆盖。

一致性检查：

- 星盘接口统一使用 `ChartRequest` 与 `ChartResult`。
- WordPress 会话表统一使用 `astral_sessions` 与 `astral_identities`。
- 知识 sessionStorage key 统一为 `lpoAstralSources`。
- 模型名统一为 `dots-studio/dots-3-note-preview:free`。
- 管理员入口凭据统一通过 `LPO_ADMIN_ENTRY_TOKEN`。

占位符检查：

- 所有步骤均包含具体文件、命令、测试断言或实现代码。
- 没有未定义的任务编号、函数或路径。
