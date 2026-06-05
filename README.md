# moex-mcp

[![CI](https://github.com/hdworker/ru-moex-mcp/actions/workflows/ci.yml/badge.svg)](https://github.com/hdworker/ru-moex-mcp/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
![Python 3.12+](https://img.shields.io/badge/python-3.12+-blue.svg)
[![Code style: ruff](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/ruff/main/assets/badge/v2.json)](https://github.com/astral-sh/ruff)
[![MCP](https://img.shields.io/badge/MCP-compatible-blueviolet)](https://modelcontextprotocol.io)
[![MOEX](https://img.shields.io/badge/MOEX-ISS%20%2F%20ALGOPACK-orange)](https://data.moex.com)
[![Tools](https://img.shields.io/badge/tools-24-green)]()

MCP-сервер с данными Московской Биржи (MOEX ISS / ALGOPACK) для AI-агентов.

Тонкая асинхронная обёртка над официальной Python-библиотекой [`moexalgo`](https://pypi.org/project/moexalgo/),
предоставляющая 24 read-only инструмента любому MCP-совместимому агенту (LLM):

* **3 meta** — обзор движков / рынков / бордов (без обращения к бирже)
* **10 market** — потоки ALGOPACK по всему рынку (candles, marketdata, orderbook, trades, tradestats, orderstats, obstats, futoi, hi2, alerts)
* **10 ticker** — потоки ALGOPACK по одному инструменту
* **1 calendar** — производственный календарь

Записывающих эндпоинтов нет: MOEX ISS по дизайну read-only, а ALGOPACK не предоставляет торговый API.
Поэтому у moex-mcp нет mandate-шлюза, kill-switch и журнала аудита — каждый инструмент вызывается напрямую,
если биржа принимает запрос.

## Возможности

| 📊 Данные | 🔌 Транспорт | 🔐 Авторизация | 🛠️ Инструменты |
|-----------|-------------|----------------|----------------|
| MOEX ISS + ALGOPACK | stdio / HTTP | ALGOPACK Bearer token | 24 read-only |
| Акции, фьючерсы, облигации, валюта | FastMCP | 4 инструмента без auth | Только чтение |
| Свечи, стакан, сделки, статистика | Python 3.12+ | `MOEXALGO_TOKEN` | Opencode skill в комплекте |

## Быстрый старт

```bash
# 1. Установка
git clone https://github.com/hdworker/ru-moex-mcp.git
cd ru-moex-mcp
uv sync --extra dev                      # или: pip install -e ".[dev]"

# 2. Настройка
cp .env.example .env
$EDITOR .env                              # укажите MOEXALGO_TOKEN (ALGOPACK Bearer)

# 3a. Запуск через stdio (для встраивания в AI-агент)
uv run python -m moex_mcp.server.mcp_server --transport stdio

# 3b. Или запуск через HTTP (для тестирования через curl)
uv run python -m moex_mcp.server.mcp_server --transport http --port 8002
```

Получите ALGOPACK API-ключ на <https://data.moex.com/personal-account> (требуется scope
`iss_algopack` для биржевых эндпоинтов; публичные ISS-эндпоинты — engine / market / security master / ticker info —
работают без учётных данных).

## Каталог инструментов

| Инструмент | Категория | Авторизация | Возвращает |
|------------|-----------|-------------|------------|
| `moex_list_engines` | meta | нет | статически: 3 движка |
| `moex_list_markets` | meta | нет | статически: 7 рынков |
| `moex_resolve_market` | meta | нет | `EQ`→`stock`, `FO`→`futures`, `FX`→`currency`, … |
| `moex_list_securities` | market | ALGOPACK | все secid на рынке |
| `moex_get_market_candles` | market | ALGOPACK | 2 последние минутные свечи на инструмент |
| `moex_get_market_marketdata` | market | ALGOPACK | текущий снимок (фильтруемый) |
| `moex_get_market_trades` | market | ALGOPACK | последние публичные сделки |
| `moex_get_market_tradestats` | market | ALGOPACK | TradeStats по всему рынку |
| `moex_get_market_orderstats` | market | ALGOPACK | OrderStats по всему рынку |
| `moex_get_market_obstats` | market | ALGOPACK | ObStats по всему рынку |
| `moex_get_market_futoi` | market | ALGOPACK | агрегированный Futoi (только FO) |
| `moex_get_market_hi2` | market | ALGOPACK | HI2 по всему рынку |
| `moex_get_market_alerts` | market | ALGOPACK | MegaAlerts по всему рынку |
| `moex_get_ticker_info` | ticker | нет (публичный ISS) | статическая информация по secid |
| `moex_get_ticker_candles` | ticker | ALGOPACK | OHLCV за `[start, end]` |
| `moex_get_ticker_orderbook` | ticker | ALGOPACK | текущий снимок стакана L2 |
| `moex_get_ticker_trades` | ticker | ALGOPACK | последние публичные сделки |
| `moex_get_ticker_tradestats` | ticker | ALGOPACK | TradeStats по одному secid |
| `moex_get_ticker_orderstats` | ticker | ALGOPACK | OrderStats по одному secid |
| `moex_get_ticker_obstats` | ticker | ALGOPACK | ObStats по одному secid |
| `moex_get_ticker_futoi` | ticker | ALGOPACK | Futoi по одному контракту (только FO) |
| `moex_get_ticker_hi2` | ticker | ALGOPACK | HI2 по одному secid |
| `moex_get_ticker_alerts` | ticker | ALGOPACK | MegaAlerts по одному secid |
| `moex_get_calendar` | calendar | ALGOPACK | производственный календарь |

### Алиасы рынков (любой из них работает)

| Каноническое | Алиасы |
|--------------|--------|
| `stock` | `stocks`, `equity`, `eq`, `shares` |
| `futures` | `forts`, `fo`, `options` |
| `currency` | `currencies`, `fx`, `selt`, `cets` |
| `bonds` | (TQOB) |
| `index` | (SNDX) |

### Таймфреймы свечей

`1min`, `5min`, `10min`, `15min`, `20min`, `30min`, `1h`, `2h`, `3h`, `6h`,
`12h`, `1D`, `5D`, `10D`, `1W`, `2W`, `4W`, `1M` — строки, которые принимает
`CandlePeriod` moexalgo.

## Подключение к AI-агентам

### Opencode: формат `mcp {}`

```jsonc
// ~/.config/opencode/opencode.json
{
  "mcp": {
    "moex": {
      "type": "local",
      "command": [
        "uv", "run", "--project", "/path/to/ru-moex-mcp", "python", "-m",
        "moex_mcp.server.mcp_server", "--transport", "stdio"
      ],
      "environment": {
        "MOEXALGO_TOKEN": "${env:MOEXALGO_TOKEN}"
      }
    }
  }
}
```

Или, если moex-mcp установлен в то же виртуальное окружение, что и агент:

```jsonc
{
  "mcp": {
    "moex": {
      "type": "local",
      "command": ["moex-mcp", "--transport", "stdio"],
      "environment": {
        "MOEXALGO_TOKEN": "${env:MOEXALGO_TOKEN}"
      }
    }
  }
}
```

### Claude Desktop / Cursor: формат `mcpServers {}`

```json
{
  "mcpServers": {
    "moex": {
      "command": "uv",
      "args": ["run", "--project", "/path/to/ru-moex-mcp", "python", "-m",
               "moex_mcp.server.mcp_server", "--transport", "stdio"],
      "env": {
        "MOEXALGO_TOKEN": "${MOEXALGO_TOKEN}"
      }
    }
  }
}
```

Или, если moex-mcp установлен в общее окружение:

```json
{
  "mcpServers": {
    "moex": {
      "command": "moex-mcp",
      "args": ["--transport", "stdio"],
      "env": {
        "MOEXALGO_TOKEN": "${MOEXALGO_TOKEN}"
      }
    }
  }
}
```

### Другие агенты (Cline, Continue, Zed и т.д.)

Совместимый клиент должен поддерживать [Model Context Protocol](https://modelcontextprotocol.io).
Формат конфигурации может отличаться — обратитесь к документации вашего агента.

## Типичные ошибки

Это самые частые ошибки при вызове инструментов moex-mcp. Подробные описания и примеры теперь
встроены в docstring каждого инструмента, но правила стоит знать заранее:

### Формат дат: только `YYYY-MM-DD`

Все аргументы `start`, `end` и `date` принимают **только дату**:

```
✅ "2026-06-04"
❌ "2026-06-04 14:00:00"   → Invalid isoformat string
❌ "2026-06-04T14:00:00"   → Invalid isoformat string
```

### Параметр `fields`: нативный массив, а не строка

```json
✅ ["SECID", "LAST", "VOLTODAY"]
❌ "[\"SECID\", \"LAST\"]"   → Input should be a valid list
```

### Лимит свечей: 500 максимум

`moex_get_ticker_candles` возвращает не более 500 свечей. Используйте `latest=true`,
чтобы получить самые свежие данные; без него вы можете получить пустой результат
или свечи с начала широкого диапазона.

## Opencode Skill

Этот репозиторий включает opencode-skill в `skills/moex-mcp-usage/`, который кодифицирует
все правила вызова, анти-паттерны и типичные сценарии. Загрузите его при работе с
инструментами moex-mcp, чтобы избежать ошибок выше.

## Формат ответов

Каждый инструмент возвращает JSON-строку. Успешные ответы сериализуются через
`json.dumps(..., default=str)`. Ошибки приводят к единому формату envelope, чтобы
агент мог ветвиться по `kind`:

```jsonc
// успех
{"market": "stock", "board": null, "securities": [{"secid": "SBER", ...}]}

// ошибка авторизации (401/403)
{"status": "error", "op": "moex_get_ticker_candles", "kind": "auth",
 "error": "moex ISS auth failure (HTTP 401): ...", "hint": "Set MOEXALGO_TOKEN..."}

// превышение лимита запросов (429)
{"status": "error", "op": "...", "kind": "rate_limit",
 "error": "...", "hint": "Back off and retry; the broker enforced its quota."}

// сетевая ошибка / таймаут
{"status": "error", "op": "...", "kind": "transport", "error": "..."}

// ошибка moexalgo / неверный аргумент
{"status": "error", "op": "...", "kind": "broker", "error": "..."}

// прочее (ValueError и т.д.)
{"status": "error", "op": "...", "kind": "internal", "error": "..."}
```

Значения `kind` стабильны и являются единственным полем, по которому агент должен ветвиться.

## Переменные окружения

| Переменная | По умолчанию | Назначение |
|------------|--------------|------------|
| `MOEXALGO_TOKEN` | (пусто = только публичный ISS) | ALGOPACK Bearer token |
| `MOEX_TOKEN` | (пусто) | алиас для `MOEXALGO_TOKEN` |
| `MOEXALGO_BASE_URL` | (авто) | переопределить базовый URL ISS (тестнет / мок) |
| `MOEX_BASE_URL` | (пусто) | алиас для `MOEXALGO_BASE_URL` |
| `MOEX_HTTP_TIMEOUT` | `300` | таймаут одного запроса (секунды) |
| `MOEX_USER_AGENT` | `moex-mcp/0.1.0` | HTTP-заголовок `User-Agent` |
| `MOEX_MCP_LOG_LEVEL` | `INFO` | уровень логирования |
| `MOEX_MCP_HOST` | `127.0.0.1` | HTTP-хост (при `--transport http`) |
| `MOEX_MCP_PORT` | `8002` | HTTP-порт (при `--transport http`) |

> **Никогда не коммитьте `.env`.** Файл по умолчанию в `.gitignore` с правами 600.
> Шаблон `.env.example` — единственный файл в репозитории, где упоминаются имена переменных.

## Архитектура

```
+---------------------+        +----------------------------+
|   AI-агент (MCP)    | stdio  |   процесс moex-mcp         |
|   Claude / Opencode |<------>|   - FastMCP сервер          |
|   Cursor / Cline    |  HTTP  |   - 24 read-инструмента     |
|                     |        |     (3+10+10+1, без записи) |
+---------------------+        +--------------+-------------+
                                             |
                                             v
                                +-------------------------+
                                |  moexalgo.Session       |
                                |  (sync httpx, через     |
                                |   asyncio.to_thread)    |
                                +-----------+-------------+
                                            |
                          +-----------------+----------------+
                          v                 v                v
                  публичный ISS      ALGOPACK /iss     ALGOPACK /iss
                  (без auth)         iss_algopack      iss_algopack
                  iss.moex.com       apim.moex.com     apim.moex.com
```

* Публичный ISS-эндпоинт (`https://iss.moex.com/iss`) не требует учётных данных
  — обслуживает запросы по движкам / рынкам / справочнику инструментов / информации о тикере.
* ALGOPACK-эндпоинт (`https://apim.moex.com/iss`) требует Bearer-токен со scope `iss_algopack`
  — обслуживает тяжёлые временные ряды.
* `moexalgo.Session` синхронный, асинхронный путь сломан (`BaseClient` проверяет `assert sync`),
  поэтому мы выполняем каждый вызов через `loop.run_in_executor(None, ...)`. Это сериализует
  обращения к бирже; параллелизм ей не нужен.

## Почему moexalgo, а не собственный httpx-клиент?

`moexalgo` — **официальный** Python-клиент, опубликованный MOEX. Он:

* Проверен на соответствие URL-конвенциям и параметрам биржи
* Единственный задокументированный путь для scope `iss_algopack`
* Поддерживается самой MOEX (API — это её публичная поверхность)

Собственный клиент — это многонедельный проект по обратной разработке имён параметров,
модели курсорной пагинации и схем ответов. moexalgo делает всё это; нам нужно лишь
обернуть его в асинхронный MCP-конверт. Лицензия moexalgo — MIT.

Единственная шероховатость — сломанный асинхронный путь клиента
(`moexalgo.session.BaseClient.__init__` проверяет `assert sync`), поэтому мы используем
синхронный `Session` и диспетчеризуем через default executor.

## Разработка

```bash
make install          # uv sync --extra dev
make test             # 48 тестов, ~2с
make lint             # ruff check
make format           # ruff format
make run-stdio        # stdio-транспорт (по умолчанию для AI-агентов)
make run-http         # HTTP-транспорт на :8002 (для curl-тестов)
```

## Лицензия

MIT
