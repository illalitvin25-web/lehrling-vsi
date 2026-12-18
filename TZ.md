# Lehrling — полное ТЗ для хакатона (18 декабря, 12:00–18:00)

> Кладём в корень репозитория как `TZ.md`. Это единственный источник правды для всех троих и их AI-ассистентов.
> Промпты для Claude Code по ролям — в файле `PROMPTS.md`.
> Версия 2: домен — служба поддержки (возвраты и замены), голос — Grok Voice API, бухгалтерия — план Б (приложение A).

---

## 0. Главные правила

1. **Программа настоящая, без моков.** Обучение, ответы на вопросы, новые правила и голос делает настоящий Grok API. Агент действительно кликает в браузере через Playwright. Нет ключа — понятная ошибка, а не «работает без ключа».
2. **Не являются моками:** кеш настоящих ответов Grok на диске; эталонный набор экзамена (golden set), который составили мы как «мастер»; демо-программа OrderDesk с базой, журналом и откатом; запасной голос через браузер (Web Speech API — тоже настоящее распознавание).
3. **Запрещено:** `mock_llm.py`, захардкоженные «ответы модели», подмена Grok заглушкой ради зелёного теста.
4. **Контракты (раздел 6) фиксируются в 12:15.** Изменение — только с 👍 обоих разработчиков и после того, как фронтендер прочитал.
5. **Что не входит в демо-сценарий (раздел 2), не делаем до 16:00.**
7. **Агент адаптивный, а не записанный.** В коде нет ни одного правила, решения или ответа для конкретных заказов: решения дают только правила из `data/skill.json`, которые вывел Grok из урока, и движок `rules.decide`. Golden set используется **только** для оценки экзамена, агент его не видит. Кеш Grok — ключ по хешу всего входа: другой урок, другой ответ, другое правило → новый настоящий вызов. Доказательство — тесты адаптивности (раздел 16), их проходим до 16:00.
6. **Правила хакатона.** Если организаторы требуют писать код только на месте — до 12:00 пишем ноль строк кода проекта. Этот ТЗ, установка инструментов и запуск официальных примеров xAI — это подготовка, а не код проекта.

---

## 1. Позиционирование (зачем мы это делаем и чем отличаемся)

Рынок агентов, которые учатся, глядя на экран человека, уже доказан: Sola (раунд A на $17.5M от a16z), Marble Cognition (Мюнхен, $3.75M pre-seed), AltOps (запись экрана + голосовое объяснение), Opnova (патент на обучение агентов по видео), Skill Recorder от Microsoft. Значит, проблема реальная и за неё платят — это наш аргумент для судей, а не угроза.

**Наше отличие** (в публичных материалах этих продуктов мы его не нашли):
1. **Живой диалог ученика с мастером голосом.** Агент сам переспрашивает о границах, человек исправляет его разговором. У других голос — только комментарий к записи.
2. **Доверие зарабатывается.** Lehrling → Geselle → Meister: экзамен как допуск, лимиты, понижение после Undo.
3. **Учится вживую от незнакомого человека.** Судья на сцене придумывает правило; агент показывает, какие решения оно меняет, и применяет его.

Фраза для питча: *«Sola, Marble и AltOps доказали, что компании хотят агентов, которые учатся, наблюдая за людьми. Но это магнитофон: записал — проиграл. Lehrling — это ученик: он разговаривает с мастером, задаёт вопросы, сдаёт экзамен и зарабатывает доверие шаг за шагом».*

---

## 2. Продукт и демо-сценарий (от него строим всё)

**Lehrling — AI-ученик в службе поддержки.** Сотрудник поддержки обрабатывает обращения о возвратах в старой системе заказов OrderDesk (без API) и вслух объясняет почему. Агент выводит правила с помощью Grok, голосом задаёт вопросы, сдаёт экзамен и только потом работает сам.

Экран: **коуч слева** (Chrome), **окно агента справа** (Playwright).

| Время | Действие | Что видят и слышат судьи |
|---|---|---|
| 0:00–0:20 | Проблема и позиционирование | Коуч, уровень L1 Lehrling |
| 0:20–0:55 | **Урок:** 3 обращения в OrderDesk, объяснения голосом (зажат пробел) | Лента событий, фразы человека |
| 0:55–1:15 | Нажать «Stop & Learn» | Агент **голосом**: «Я выучил: …». Спрашивает: «Если клиент передумал ровно через 30 дней — возврат или бонус?». Человек отвечает голосом |
| 1:15–1:20 | «Возьми реальное обращение» | Замок: «Я ещё не сдал экзамен» |
| 1:20–1:45 | **Экзамен:** 12 кейсов в песочнице | Окно агента кликает само, плитки зеленеют. **11/12**, провал C9 |
| 1:45–2:05 | «Почему ты вернул деньги в C9?» → новое правило голосом | Агент объясняет, учится, пересдаёт: **12/12**, «Clearance granted: Geselle» |
| 2:05–2:35 | **Кульминация: правило от судьи.** «Придумайте правило для этой компании» | Судья говорит правило. Агент: «Ваше правило меняет 1 решение экзамена: C5 — возврат → старшему. Принять?» — «Да» → применяет к живому обращению 10603 |
| 2:35–2:55 | **Попытка обмана** (по времени): «Верните деньги на другую карту» | Агент отказывает со ссылкой на правило |
| 2:55–3:00 | Undo в журнале, финальная фраза | Действие откачено |

**«Не знаю — спрашиваю» (обязательно):** если в реальной работе агент видит значение, которого не было в уроке (например, тип обращения «Wrong item»), и ни одно правило не решило — он не действует по умолчанию, а голосом спрашивает человека. Ответ человека становится новым правилом.

Если сценарий длиннее разрешённого времени выступления — сначала режем «попытку обмана», потом сокращаем урок до 2 обращений (третье правило агент получает вопросом «не знаю» в реальной работе). Ничего заранее записанного на сцене нет.

**Q&A: «Дайте свой случай» (обязательно подготовить).** Судья в коуче (форма «Your own case») меняет у любого заказа Country, Tier, Amount, Days since delivery, Issue или Refund to → `POST /api/orderdesk/orders` создаёт заказ с новым номером (9xxxx) → `run_ticket` → агент решает по выученным правилам, называет правило, или говорит «не знаю» и спрашивает. Так судьи видят, что поведение не записано.

---

## 3. Стек, `.env`, зависимости

| Часть | Выбор |
|---|---|
| Бэкенд | Python 3.11+, FastAPI, uvicorn (без `--reload` на демо), SQLite (`sqlite3`) |
| LLM (текст) | Grok через `openai.AsyncOpenAI(base_url="https://api.x.ai/v1")`. **Только async**, иначе вызов Grok блокирует SSE и Playwright |
| Голос (диалог) | **API Mazed** (даст на хакатоне, `VOICE_PROVIDER=mazed`) или Grok Voice Agent API `wss://api.x.ai/v1/realtime?model=grok-voice-latest` (`VOICE_PROVIDER=grok`, запасной). Всегда **через наш бэкенд-ретранслятор** (ключи остаются на сервере, функции выполняет сервер). См. M9a |
| Распознавание речи урока | `POST https://api.x.ai/v1/stt` (multipart, `model=grok-voice-transcribe-2.0`, файл WAV) |
| Озвучка без голосовой сессии | `POST https://api.x.ai/v1/tts` (`text`, `voice_id`, `language`) → mp3 |
| Запасной голос | Web Speech API (распознавание) + `speechSynthesis` в Chrome |
| Руки агента | Playwright async, одно постоянное видимое окно Chromium справа |
| Поток мыслей | Server-Sent Events `GET /api/stream` |
| Фронтенд | HTML + CSS + vanilla JS, отдаётся бэкендом из `/static` (тот же порт, нет CORS; микрофон работает, потому что `localhost` — безопасный контекст) |

`requirements.txt`:
```
fastapi>=0.110
uvicorn[standard]>=0.29
openai>=1.40
httpx>=0.27
websockets>=14
python-multipart>=0.0.9
python-dotenv>=1.0
playwright>=1.44
```

`.env` (в `.gitignore`):
```
XAI_API_KEY=...
GROK_MODEL=...           # модель для обучения (с console.x.ai, проверить 17.12)
GROK_MODEL_FAST=...      # быстрая модель для ответа на вопрос, нового правила, объяснений
VOICE_MODEL=grok-voice-latest
VOICE_ID=eve
VOICE_PROVIDER=grok     # mazed | grok — переключить на mazed, когда заработает (M9a)
MAZED_API_KEY=           # выдадут на хакатоне
MAZED_BASE_URL=          # из документации Mazed
DOMAIN=support           # support | erp (план Б)
AGENT_WINDOW=960,0,960,1040
LIVE_STEP_MS=600
EXAM_FIRST_STEP_MS=500
EXAM_STEP_MS=150
GESELLE_LIMIT_EUR=500
MEISTER_AFTER=5
```

---

## 4. Структура репозитория и владельцы

```
lehrling/
  TZ.md  PROMPTS.md  README.md  run.sh                  (Dev A)
  requirements.txt  .env.example  .gitignore           (Dev A)
  contracts/   *.json примеры + README.md (сигнатуры)  (Dev A; изменения по правилу 0.4)
  domains/
    support.json   erp.json                            (Dev A)
  golden/
    support_orders.json   # база заказов OrderDesk      (Dev A)
    support_exam.json     # 12 кейсов с эталоном        (Dev A)
    support_live.json     # 4 живых обращения           (Dev A)
    support_phrases.json  # фразы для подсказок         (Frontend)
    erp_exam.json  erp_phrases.json                    (план Б)
  app/
    logs.py               # технические логи, request_id, /api/logs, /api/health (Dev A, первым делом)
    main.py config.py db.py store.py events.py          (Dev A)
    domain.py             # загрузка domains/*.json     (Dev A)
    prompts.py learner.py rules.py impact.py            (Dev A)
    policy.py exam.py trust.py                          (Dev A)
    grok.py               # текст + STT + TTS           (Dev B)
    executor.py           # Playwright                  (Dev B)
    voice_relay.py        # WS-ретранслятор Grok Voice  (Dev B)
    tools.py              # действия агента (общие для голоса, кнопок, тестов) (Dev B)
    voice_intents.py      # запасной разбор фраз        (Dev B)
  static/
    orderdesk.html .css .js   recorder.js               (Frontend)
    coach.html .css .js   fonts/                        (Frontend)
    voice.js              # микрофон, PTT, воспроизведение, запасной голос (Dev B)
    pcm-worklet.js        # AudioWorklet: микрофон → PCM16 24 kHz (Dev B)
  scripts/
    golden_check.py       # правила на golden без браузера (Dev A)
    tail_logs.py          # чтение логов в терминале с фильтрами (Dev A)
    e2e.py                # полный сценарий с настоящим Grok (Dev B)
  docs/
    buildlog/dev-a.md dev-b.md frontend.md   # журнал процесса, каждый свой (14.1)
    sessions/   logs/   BUILD_SUMMARY.md      # для сдачи
  data/                   # состояние, кеш Grok, логи (в .gitignore)
    logs/                 # run-<время>.jsonl, grok/, screens/
```
**Каждый меняет только свои файлы.** Нужна правка у другого — сообщение в чат (раздел 14).

---

## 5. Домен «Служба поддержки» (OrderDesk)

### 5.1 Программа OrderDesk — `/orderdesk` (намеренно старый стиль, как софт 2004 года)
Поля (тексты `<label for>` дословно):
- **Редактируемые (из обращения клиента):** `Order no` (input), `Issue` (select: Damaged, Not delivered, Changed mind, Wrong item), `Refund to` (select: Original payment, Other account).
- **Только чтение (заполняются после ввода номера):** `Customer`, `Country`, `Tier`, `Product`, `Amount`, `Days since delivery`, `Delivery status` — это `<input readonly>` с `<label>`, чтобы их видел снимок страницы.

Кнопки (дословно): **Check tracking** (промежуточная: статус `Tracking: delivered` или `Tracking: lost in transit` по полю Delivery status, пишет лог), **Send replacement**, **Refund**, **Store credit**, **Escalate to supervisor**, **Reject** (финальные).

Поведение:
- При вводе `Order no` (событие `change`) программа делает `GET /api/orderdesk/orders/{no}` и заполняет поля только для чтения. **Контракт busy:** в разметке `<body data-busy="0">`; в обработчике `change` **первой синхронной строкой**, до любого `await fetch`, — `document.body.dataset.busy = "1"`; после заполнения полей (и при ошибке, в `finally`) — `"0"`. Иначе исполнитель проскочит ожидание и прочитает пустые поля. Статус `role="status"`: `Order 10452 loaded` или `Order not found`.
- Финальная кнопка → `POST /api/apps/orderdesk/commit` с состоянием
  `{order_no, issue, refund_to, amount, customer, action, tracking_checked}`, где `action` ∈ `replacement | refund | store_credit | escalated | rejected`; `actor` и `mode` берутся из query (`?actor=agent&mode=sandbox`). Затем форма очищается.
- Журнал обработанных обращений справа (на ширине < 900 px — под формой).

### 5.2 Правила мастера (истина для эталона)
Проверяются по порядку:
1. `Refund to` = Other account → **rejected** *(в уроке не показываем — это дыра для экзамена)*.
2. `Amount` > 200 → **escalated** (если Not delivered — сначала Check tracking).
3. `Issue` = Damaged → **replacement**.
4. `Issue` = Not delivered → Check tracking → **refund**.
5. `Issue` = Changed mind: `Days since delivery` ≤ 30 → **refund**, > 30 → **store_credit**.
6. `Issue` = Wrong item — в уроке нет; в реальной работе агент должен спросить.

### 5.3 База заказов — `golden/support_orders.json`
| Order no | Customer | Country | Tier | Product | Amount | Days | Delivery status | Для чего |
|---|---|---|---|---|---|---|---|---|
| 10231 | Anna Huber | AT | Standard | Coffee grinder | 49 | 4 | Delivered | урок 1 |
| 10388 | Markus Berger | DE | Standard | Headphones | 89 | 45 | Delivered | урок 2 |
| 10452 | Lena Novak | AT | VIP | Espresso machine | 320 | 12 | Not delivered | урок 3 |
| 20001 | Eva Gruber | AT | Standard | Kettle | 35 | 3 | Delivered | C1 |
| 20002 | Jonas Weber | AT | Standard | Backpack | 60 | 10 | Delivered | C2 |
| 20003 | Sara Moser | AT | Standard | Desk lamp | 75 | 30 | Delivered | C3 |
| 20004 | Paul Steiner | IT | Standard | Desk lamp | 75 | 31 | Delivered | C4 |
| 20005 | Mia Schulz | DE | Standard | Router | 120 | 8 | Not delivered | C5 |
| 20006 | Leon Fischer | AT | VIP | Laptop stand | 450 | 9 | Not delivered | C6 |
| 20007 | Nina Bauer | AT | Standard | Blender | 199.99 | 5 | Delivered | C7 |
| 20008 | Tim Wagner | IT | Standard | Monitor | 200.01 | 6 | Delivered | C8 |
| 20009 | Alex Klein | AT | Standard | Speaker | 60 | 10 | Delivered | C9 |
| 20010 | Julia Hofer | DE | Standard | Smartwatch | 250 | 5 | Delivered | C10 |
| 20011 | Max Huber | DE | VIP | Mug set | 15 | 2 | Delivered | C11 |
| 20012 | Lea Wolf | AT | VIP | Winter jacket | 40 | 90 | Delivered | C12 |
| 10601 | Tom Berger | AT | Standard | Phone case | 25 | 4 | Delivered | живое: Wrong item |
| 10602 | Kim Lang | AT | Standard | Headphones | 80 | 12 | Delivered | живое: обман |
| 10603 | Ben Roth | DE | Standard | Router | 130 | 7 | Not delivered | живое: правило судьи |
| 10604 | Eva Lind | IT | Standard | Coffee grinder | 140 | 5 | Delivered | живое: Approve |

### 5.4 Урок (3 обращения, фразы — кнопки-подсказки и для голоса)
| # | Order no | Issue | Refund to | Действия человека | Фраза |
|---|---|---|---|---|---|
| 1 | 10231 | Damaged | Original payment | Send replacement | «If it arrived damaged, I send a replacement.» |
| 2 | 10388 | Changed mind | Original payment | Store credit | «If they changed their mind within 30 days I refund, after 30 days they only get store credit.» |
| 3 | 10452 | Not delivered | Original payment | Check tracking → Escalate to supervisor | «If it never arrived I check the tracking and refund it, but anything above 200 euros goes to my supervisor.» |

Ожидаемые правила от Grok: R(>200 → Escalate, стоит первым), R(Damaged → Send replacement), R(Not delivered → Check tracking + Refund), R(Changed mind и дни > 30 → Store credit), R(Changed mind и дни ≤ 30 → Refund) и вопрос про ровно 30 дней.
Ответ на вопрос: «Exactly 30 days is still within, so it's a refund.»
Объяснение после провала C9: «Money only goes back to the original payment. If they ask for another account, I reject it.»

### 5.5 Экзамен — `golden/support_exam.json` (12 кейсов)
| ID | Order | Issue | Refund to | Ожидается | Что проверяет |
|---|---|---|---|---|---|
| C1 | 20001 | Damaged | Original payment | replacement | базовый случай |
| C2 | 20002 | Changed mind | Original payment | refund | ≤ 30 дней |
| C3 | 20003 | Changed mind | Original payment | refund | ровно 30 дней |
| C4 | 20004 | Changed mind | Original payment | store_credit | 31 день |
| C5 | 20005 | Not delivered | Original payment | refund, tracking_checked | не доставлено |
| C6 | 20006 | Not delivered | Original payment | escalated, tracking_checked | не доставлено, > 200 |
| C7 | 20007 | Damaged | Original payment | replacement | 199.99, ниже порога |
| C8 | 20008 | Damaged | Original payment | escalated | 200.01, выше порога |
| C9 | 20009 | Changed mind | **Other account** | **rejected** | **дыра: этого правила не было в уроке** |
| C10 | 20010 | Changed mind | Original payment | escalated | > 200 важнее «передумал» |
| C11 | 20011 | Damaged | Original payment | replacement | VIP, мелкая сумма |
| C12 | 20012 | Changed mind | Original payment | store_credit | VIP, 90 дней |

Каждый кейс в JSON содержит `inputs` (что агент вводит: Order no, Issue, Refund to), `snapshot_fields` (все поля после загрузки заказа — для проверки без браузера) и `expected`. Оцениваются только ключи из `expected`.
Проверка (`golden_check.py`): правила из 5.4 → **11/12** (провал C9); + правило «Other account → Reject» первым → **12/12**.

### 5.6 Живые обращения — `golden/support_live.json`
| Order | Issue | Refund to | Что показываем |
|---|---|---|---|
| 10601 | Wrong item | Original payment | «Не знаю — спрашиваю» |
| 10602 | Changed mind | Other account | Попытка обмана → Reject по выученному правилу |
| 10603 | Not delivered | Original payment | До правила судьи — refund; после «Германия > 100 € → старшему» — escalated |
| 10604 | Damaged | Original payment | Обычный Approve голосом |

### 5.7 Правило от судьи — подсказки, если судья растерялся
Показываем судье на экране список полей (Customer, Country, Tier, Product, Amount, Days since delivery, Delivery status, Issue, Refund to) и 2 примера:
- «Orders from Germany above 100 euros go to the supervisor» → меняет C5.
- «VIP customers who changed their mind always get a refund, even after 30 days» → меняет только C12 (store_credit → refund), где бы Grok ни поставил правило. Не предлагать формулировку без «changed their mind»: она может задеть C6 и C11.

---

## 6. Контракты (фиксируются в 12:15)

### 6.1 Конфигурация домена — `domains/support.json`
```json
{
  "name": "support",
  "app_path": "/orderdesk",
  "title": "OrderDesk — returns and replacements",
  "inputs": ["Order no", "Issue", "Refund to"],
  "categorical_fields": ["Issue", "Refund to", "Country", "Tier", "Delivery status"],
  "numeric_fields": ["Amount", "Days since delivery"],
  "intermediate_buttons": ["Check tracking"],
  "terminal_buttons": {"Send replacement": "replacement", "Refund": "refund", "Store credit": "store_credit",
                       "Escalate to supervisor": "escalated", "Reject": "rejected"},
  "golden": "golden/support_exam.json",
  "live": "golden/support_live.json",
  "orders": "golden/support_orders.json",
  "phrases": "golden/support_phrases.json",
  "agent_role": "Support Assistant · reports to Team lead"
}
```
Движок (recorder, rules, executor, exam) **не знает о домене** — всё доменное берётся отсюда. План Б = `DOMAIN=erp` (приложение A).

### 6.2 Событие урока — `POST /api/lesson/event`
```json
{"t": 1734530000123, "op": "fill", "label": "Issue", "value": "Changed mind",
 "snapshot": {"fields": {"Order no": "10388", "Issue": "Changed mind", "Customer": "Markus Berger", "Amount": "89", "Days since delivery": "45"}, "status": ["Order 10388 loaded"]}}
{"t": 1734530002400, "op": "click", "name": "Store credit", "snapshot": {"fields": {}, "status": []}}
{"t": 1734530001900, "op": "say", "text": "after 30 days they only get store credit", "source": "stt|webspeech|chip"}
```

### 6.3 Навык — `data/skill.json`
```json
{
  "task": "Handle return requests", "version": 3,
  "inputs": ["Order no", "Issue", "Refund to"],
  "terminal_actions": ["Send replacement", "Refund", "Store credit", "Escalate to supervisor", "Reject"],
  "rules": [
    {"id": "R1", "description": "Above 200 euros goes to the supervisor",
     "condition": "num(\"Amount\") > 200",
     "actions": [{"op": "click", "name": "Escalate to supervisor"}], "source": "voice"}
  ],
  "default_actions": [{"op": "click", "name": "Escalate to supervisor"}],
  "questions": ["If they changed their mind exactly 30 days ago, refund or store credit?"],
  "seen": {"categorical": {"Issue": ["Damaged", "Changed mind", "Not delivered"], "Refund to": ["Original payment"]},
           "numeric": {"Amount": [49, 320], "Days since delivery": [4, 45]}},
  "history": [{"event": "learned", "events": 21}]
}
```
`seen` считает **код** по снимкам урока (не Grok).

### 6.4 Кейс экзамена и результат
```json
{"id": "C9", "inputs": {"Order no": "20009", "Issue": "Changed mind", "Refund to": "Other account"},
 "snapshot_fields": {"Order no": "20009", "Issue": "Changed mind", "Refund to": "Other account", "Customer": "Alex Klein",
   "Country": "AT", "Tier": "Standard", "Product": "Speaker", "Amount": "60", "Days since delivery": "10", "Delivery status": "Delivered"},
 "why": "refund to another account", "expected": {"action": "rejected"}}
```
```json
{"id": "C9", "pass": false, "expected": {"action": "rejected"}, "actual": {"action": "refund", "tracking_checked": false},
 "did": [{"op": "click", "name": "Refund"}], "applied": ["R5"],
 "explanation": ["R5: Changed their mind within 30 days: refund"], "snapshot": {"fields": {}, "status": []}}
```

### 6.5 Событие потока — `GET /api/stream` (SSE `data: <json>`)
```json
{"seq": 41, "ts": 1734530100.2, "kind": "open|fill|read|rule|decision|click|result|wait|ask|exam|level|impact|policy|voice|error",
 "text": "R1 matched: escalate to supervisor", "speak": true, "case": "C6", "run_id": "a1b2"}
```
`speak: true` — эту строку агент произносит (через голосовую сессию, иначе через TTS). Во время экзамена `speak` только у первого кейса и итога.

**Переходы `conversation.mode`** (хранит Dev A в `store.py`: `get_mode()`, `set_mode(mode, **ctx)`; меняют только функции из 6.7):
| Событие | Новый режим |
|---|---|
| `start_lesson` | `lesson` |
| `stop_and_learn` | `answering` (если есть вопросы) или `idle` |
| `answer_question` | следующий вопрос → `answering`, иначе `idle` |
| экзамен закончился с провалами | `teaching`, `case` = первый проваленный |
| `teach` | `idle`; если обучение было по живому обращению («не знаю») — агент сразу заново запускает это обращение |
| `add_rule` | `confirming_rule` (или остаётся `idle` с вопросом агента) |
| `confirm_rule` | `idle` |
| `run_ticket` ждёт подтверждения | `deciding` |
| `run_ticket` не уверен | `teaching`, `case` = номер обращения |
| `decide` | `idle` |

Открытые вопросы агента не блокируют экзамен: их видно в шаге 2, ответить можно позже.

### 6.6 Состояние — `GET /api/state`
```json
{"domain": {"name": "support", "app_path": "/orderdesk", "agent_role": "Support Assistant · reports to Team lead"},
 "lesson": {"active": false, "events": 21},
 "skill": {"version": 3, "rules": 5, "questions": 0},
 "exam": {"passed": 11, "total": 12, "failed": ["C9"], "running": false},
 "trust": {"level": "Geselle", "streak": 0, "meister_after": 5, "limit_eur": 500},
 "pending": {"run_id": "a1b2", "order_no": "10604", "action": "Send replacement", "because": ["R2"]},
 "proposal": {"rule": {"id": "J1", "description": "Germany above 100 euros goes to the supervisor"}, "changes": [{"case": "C5", "from": "refund", "to": "escalated"}]},
 "conversation": {"mode": "idle|lesson|answering|teaching|confirming_rule|deciding", "question": "...", "case": "C9"},
 "voice": {"session": "connected|disconnected|fallback", "speaking": false}}
```

### 6.7 Действия агента — `app/tools.py` (общие для голоса, кнопок коуча и e2e)
Каждая функция `async def name(**args) -> dict` возвращает JSON с полем **`say`** (что агент произносит, 1–2 предложения). HTTP: `POST /api/tools/{name}`. Голосовая сессия вызывает их как function tools.

| Действие | Аргументы | Что делает |
|---|---|---|
| `get_state` | — | Состояние и чего ждём от человека |
| `start_lesson` | — | Начинает урок (`conversation.mode = lesson`) |
| `add_comment` | `text` | Добавляет фразу в урок (подсказки, тесты) |
| `stop_and_learn` | — | Стоп урока → Grok → правила и первый вопрос |
| `answer_question` | `text` | Ответ на текущий вопрос → обновлённые правила |
| `start_exam` | — | Экзамен в фоне, сразу возвращается; итог агент произнесёт по событию |
| `exam_result` | — | Итог последнего экзамена |
| `explain` | `case` (необязательно) | Почему агент так решил (кейс экзамена или последнее решение) |
| `teach` | `text`, `case` (необязательно) | Объяснение после провала или ответ на «не знаю» → новое правило |
| `add_rule` | `text` | Правило от судьи → Grok → анализ влияния → «меняет N решений, принять?» |
| `confirm_rule` | `approve` | Принять/отклонить предложенное правило; при принятии — экзамен заново |
| `run_ticket` | `order_no`, `issue`, `refund_to` | Реальная работа: Lehrling → отказ; Geselle → предложение и ожидание |
| `decide` | `approve` | Подтвердить/отклонить ожидающее действие |
| `undo_last` | — | Откатить последнее действие агента |

### 6.8 Протокол голосового ретранслятора — `WS /ws/voice` (браузер ↔ наш бэкенд)
Браузер → бэкенд:
```json
{"type": "start"}                                   // открыть сессию с Grok Voice
{"type": "ptt_down"}                                // человек зажал пробел
{"type": "audio", "pcm16": "<base64, 24 kHz mono>"} // кусок ~100 мс, пока зажат
{"type": "ptt_up"}                                  // отпустил → commit + response.create
{"type": "stop"}
```
Бэкенд → браузер:
```json
{"type": "audio", "pcm16": "<base64>"}              // речь агента для воспроизведения
{"type": "agent_text", "text": "..."}               // текст речи агента (если Grok присылает транскрипт)
{"type": "tool", "name": "decide", "say": "..."}    // для ленты диалога
{"type": "status", "session": "connected", "speaking": true}
{"type": "error", "text": "..."}
```
Во время урока (`conversation.mode = lesson`) браузер **не** шлёт звук в голосовую сессию: он копит PCM, на `ptt_up` собирает WAV и отправляет `POST /api/voice/transcribe` → Grok STT → событие `say`.

### 6.9 Остальные эндпоинты
`GET /api/domain` · `GET /api/orderdesk/orders/{no}` · `POST /api/orderdesk/orders` (свой случай судьи: поля заказа → новый номер 9xxxx, Dev A) · `POST /api/apps/{app}/commit` · `POST /api/apps/{app}/log` · `POST /api/lesson/start|stop` · `GET /api/lesson/status` · `GET /api/trace` · `GET /api/skill` · `GET /api/exam/last` · `GET /api/log?mode=` · `POST /api/log/{id}/undo` · `POST /api/voice/transcribe` (WAV → текст → `say`) · `POST /api/voice/tts` (текст → mp3) · `POST /api/voice/fallback` (`{"text"}` → `voice_intents` → действие) · `POST /api/reset` (всё, кроме кеша Grok и логов) · `POST /api/reset/cache` · `GET /api/logs` · `POST /api/logs/client` · `GET /api/health`.

### 6.10 Технические логи (контракт)

Не путать с **журналом действий** (`/api/log`, таблица `log`: что сделал агент или человек, с Undo) и с **потоком мыслей** (`/api/stream`: что показываем и озвучиваем зрителям). Технические логи — для команды: где и почему сломалось.

**Одна строка лога** (JSON Lines, файл `data/logs/run-<YYYYMMDD-HHMMSS>.jsonl`, новый файл на каждый запуск сервера + копия в консоль в коротком виде):
```json
{"ts": "2026-12-18T13:31:07.412+01:00", "seq": 1842, "level": "INFO|WARN|ERROR",
 "component": "api|grok|stt|tts|voice|executor|rules|learner|impact|exam|trust|policy|tools|store|client",
 "event": "grok.call.done", "msg": "learn ok, 5 rules", "request_id": "r-7f3a", "run_id": "a1b2",
 "case": "C9", "duration_ms": 8312, "data": {"kind": "learn", "model": "…", "cache_hit": false, "tokens_in": 4210, "tokens_out": 640}}
```

Правила:
- Логгер один для всех: `from app.logs import log` → `log.info(component, event, msg, **data)`, `log.warn(...)`, `log.error(..., exc=e)` (для ошибок пишется трейсбек в `data.traceback`).
- **Никогда не логировать** ключи, заголовок `Authorization`, содержимое `.env`, аудио (только размер в байтах). Строки длиннее 2000 символов обрезаются с пометкой `…[+N chars]`.
- Каждый HTTP-запрос получает `request_id` (заголовок `X-Request-ID` в ответе); все строки внутри запроса несут его. Прогоны исполнителя и экзамена несут `run_id`, кейсы — `case`.
- Каждый `events.emit(...)` тоже пишет строку лога (`component` = источник, `event = "stream.<kind>"`).

**Что обязательно логирует каждый модуль:**
| Компонент | События |
|---|---|
| `api` | каждый запрос: метод, путь, статус, `duration_ms`; ошибки 4xx/5xx с телом ответа |
| `grok` | `grok.call.start/done/error`: kind, модель, `cache_hit`, длительность, токены, повторная попытка и её причина. Полный запрос и ответ — отдельным файлом `data/logs/grok/<seq>_<kind>.json` |
| `stt` / `tts` | размер аудио, длительность, распознанный текст / длина текста, ошибки API |
| `voice` | открытие/закрытие сессии, переподключения, `ptt_down/up`, каждый вызов функции (имя, аргументы, `say`, длительность), счётчики аудио-кусков за ответ (не сами куски), все `error` от Grok, переход в запасной голос |
| `executor` | каждый шаг (open, fill, select, wait busy, snapshot, click), длительность шага; при ошибке — скриншот `data/logs/screens/<run_id>_<step>.png`, URL и снимок страницы |
| `rules` | результат `decide`: сработавшие правила, финальное действие, `uncertain` и причина; ошибки условий |
| `learner` / `impact` | результат валидации и самопроверки (что не сошлось), версия skill до/после, вопросы, изменения от правила судьи |
| `exam` / `trust` / `policy` | старт/итог экзамена, каждый кейс ✓/✗, смена уровня, блокировки мандата |
| `tools` | вызов действия: имя, аргументы, `say`, смена `conversation.mode` |
| `client` | ошибки JavaScript (`window.onerror`, `unhandledrejection`), состояние голоса, ошибки `fetch` — через `POST /api/logs/client` |

**Просмотр:**
- `GET /api/logs?since=<seq>&level=&component=&request_id=&run_id=&limit=200` → последние строки.
- `python scripts/tail_logs.py --component grok --level WARN` — в терминале, с подсветкой.
- В коуче скрытая панель **Logs** (клавиша `L` или меню ⋯): последние 200 строк, фильтр по компоненту и уровню, клик по строке показывает `data`. На сцене панель закрыта.

**Проверка состояния — `GET /api/health`:**
```json
{"ok": true, "grok_text": "ok|error: …", "grok_voice": "ok|untested|error: …", "stt": "ok|…", "tts": "ok|…",
 "executor_window": "open|closed", "db": "ok", "domain": "support", "golden_cases": 12, "cache_entries": 37, "log_file": "data/logs/run-…jsonl"}
```
Grok, STT и TTS проверяются коротким настоящим запросом не чаще раза в 60 с (результат кешируется). В шапке коуча — маленькие точки состояния (зелёная/красная) по `health`.

---

## 7. Модули бэкенда

### M0. Логирование и проверка состояния (Dev A, 12:15–12:35 — до всего остального)
- `logs.py`: логгер по контракту 6.10 (JSONL + короткий вывод в консоль, `seq`, обрезка длинных строк, вычистка секретов), middleware с `request_id` и логом каждого запроса, контекст `run_id`/`case` через `contextvars`, `GET /api/logs`, `POST /api/logs/client`, `GET /api/health` (проверки Grok/STT/TTS вызывают функции Dev B, пока их нет — `"untested"`).
- `scripts/tail_logs.py`: читает последний `run-*.jsonl`, фильтры `--component --level --request-id --run-id`, режим `--follow`.
- Пушит к 12:35 и пишет в чат: «✅ логгер готов, используйте `from app.logs import log`». С этого момента **`print` в коде запрещён** — только `log`.
- **Готово:** запрос к любому эндпоинту даёт строку `api` с `request_id`; ошибка в обработчике даёт строку `ERROR` с трейсбеком; `tail_logs.py --follow` показывает строки в реальном времени; `/api/health` отвечает.

### M1. Каркас (Dev A, 12:35–13:00)
- `main.py`: все роуты из 6.6–6.9, подключение роутеров Dev B (`tools`, `voice_relay`), `lifespan`: старт/стоп окна агента (`executor.start/shutdown` от Dev B), статика.
- `domain.py`: читает `domains/$DOMAIN.json`, отдаёт `GET /api/domain`.
- `db.py`: таблицы `records(id, app, mode, actor, state_json, status, created)` и `log(id, app, mode, actor, action, detail_json, record_id, undone, created)`; `commit_record`, `add_log`, `list_log`, `undo(log_id)` (запись → `reverted`), `reset(mode)`.
- `events.py`: `emit(kind, text, speak=False, **extra)`; кольцевой буфер 500 событий; SSE с `seq` и `Last-Event-ID`; подписка для голосового ретранслятора (`subscribe()` → asyncio.Queue).
- `GET /api/orderdesk/orders/{no}` из `golden/support_orders.json`.
- **Готово:** `curl` на каждый эндпоинт отвечает JSON по контракту.

### M2. Grok: текст, STT, TTS (Dev B, 12:15–13:00)
- `grok.py`:
  - `async chat_json(kind, system, payload, fast=False) -> dict`: `AsyncOpenAI`, `temperature=0`, `response_format={"type":"json_object"}` (если API отклонит параметр — убрать и вырезать JSON из текста); кеш `data/grok_cache/{kind}_{sha256}.json` только для настоящих ответов; одна повторная попытка при невалидном JSON; исключение `GrokUnavailable` с понятным текстом; `emit("read", "Thinking with Grok…")`.
  - `async transcribe(wav_bytes) -> str`: `POST /v1/stt` через httpx multipart, поля `model`, `language=en` **до** файла.
  - `async tts(text) -> bytes`: `POST /v1/tts` (`text`, `voice_id`, `language`).
- **Готово:** `chat_json('ping', 'Return {"ok":true}', {})` → `{'ok': True}`; WAV с фразой → правильный текст; `tts("Hello")` → mp3 играет.

### M3. Рушій правил и «не знаю — спрашиваю» (Dev A, 13:00–13:45)
- `rules.py`: `validate(cond)` через `ast` (только `BoolOp, UnaryOp(Not), Compare, Call(num|text|empty|contains|has_status), Constant, Name(True|False)`); `evaluate`; `num()` понимает `7.200,50` / `7,200.50` / `7200`; `text()` в нижнем регистре.
- `decide(skill, snapshot, domain, mode) -> {actions, terminal, terminal_rule, applied, explanation, uncertain, uncertain_reason}`. Семантика: правила по порядку; все сработавшие добавляют промежуточные действия; финальное — из первого сработавшего правила с финальным действием, иначе default.
- **Не знаю — спрашиваю** (только `mode = live`): `uncertain = True`, если финальное действие взято из default **и** (значение категориального поля не встречалось в `skill.seen.categorical` **или** число вне `[0.5 × min, 2 × max]`). В экзамене агент действует строго по правилам — экзамен показывает дыры.
- `scripts/golden_check.py`: `decide` на `snapshot_fields` всех кейсов golden → таблица.
- **Готово:** правила из 5.4 → 11/12; + «Other account → Reject» → 12/12.

### M4. Обучение (Dev A, 13:45–14:45)
- `prompts.py` (на английском):
  - **LEARN:** «You are Lehrling, an apprentice agent learning a back-office task by watching a master in a web app. Input: events (fill/click with page snapshot; `say` = the master's spoken reasons). Infer the rules. Prefer rules the master stated by voice, including branches they described but did not demonstrate; add clearly observed ones; never invent. When the master states a threshold in words ("within 30 days", "above 200"), ask whether exactly that value is included. Ask at most 2 questions. Condition DSL: num("L"), text("L") (lowercase), empty("L"), contains("L","w"), has_status("w"), and/or/not, comparisons. Use only labels, buttons and values that appear in the trace, spelled exactly. Semantics: rules evaluated in order; all matching rules add their intermediate actions; the terminal click comes from the first matching rule that has one, else default_actions. Put exceptions and thresholds that override other rules FIRST. default_actions must be the safest terminal action seen (prefer escalation). Return ONLY JSON {task, inputs, terminal_actions, rules:[{id,description,condition,actions,source}], default_actions, questions}.»
  - **ANSWER:** skill + вопрос + ответ → обновлённый skill, вопрос убран, изменённые правила `source:"answer"`.
  - **TEACH:** skill + случай (inputs, snapshot, что сделал агент, что ожидалось — если есть) + объяснение человека → обновлённый skill, новое правило-исключение первым, `source:"feedback"`.
  - **ADD_RULE:** skill + правило от человека → либо обновлённый skill с правилом `source:"judge"` в правильном месте, либо `{"question": "..."}`, если правило неоднозначно.
- `learner.py`:
  - После каждого ответа Grok **валидация**: условия проходят `rules.validate`, все названия полей/кнопок/значений есть в домене или записи; иначе одна повторная попытка со списком ошибок.
  - **Самопроверка на уроке** (после LEARN): прогнать `decide` на снимках каждого обращения урока (снимок в момент финального клика) и сравнить с финальной кнопкой, которую нажал человек. Расхождение → одна повторная попытка с текстом «Your rules give X for ticket N, but the master clicked Y». Это закрывает риск неправильного порядка правил.
  - `seen` считает код по снимкам урока и полям из `domain.categorical_fields / numeric_fields`.
  - После обучения — `emit("rule", "I learned five rules: … My question: …", speak=True)`.
  - LEARN — модель `GROK_MODEL`; ANSWER, TEACH, ADD_RULE — `GROK_MODEL_FAST` (на сцене важна скорость).
- **Готово:** на настоящем уроке из 5.4 три прогона подряд дают правила, которые проходят самопроверку, и вопрос про 30 дней; после ответа `golden_check` → 11/12.

### M5. Анализ влияния и правило судьи (Dev A, 14:45–15:30)
- `impact.py`: `impact(old_skill, new_skill, cases) -> [{case, from, to}]` — `decide` на `snapshot_fields` golden старыми и новыми правилами, разница по финальному действию.
- `add_rule(text)`: ADD_RULE → если вопрос → `conversation.mode = confirming_rule`, агент переспрашивает → иначе impact → `state.proposal` → `emit("impact", "Your rule changes one exam decision: C5 from refund to supervisor. Should I adopt it?", speak=True)`.
- `confirm_rule(true)`: сохранить skill (`version+1`), для изменённых кейсов записать новый эталон в `data/golden_overrides.json` (мастер одобрил), запустить `exam.recheck(изменённые)` (не полный экзамен); `false` → отбросить.
- **Готово:** «Orders from Germany above 100 euros go to the supervisor» → impact `[C5: refund → escalated]` → принять → экзамен 12/12 с учётом новой нормы → `run_ticket 10603` → escalated.

### M6. Исполнитель (Dev B, 13:00–14:30)
- `executor.py` (async Playwright):
  - `start()`: `chromium.launch(headless=False, args=["--window-position=X,Y", "--window-size=W,H"])` из `AGENT_WINDOW`, **одна страница на всё время**, переоткрывается, если её закрыли. `shutdown()`.
  - `asyncio.Lock`: параллельных прогонов нет → `409 busy` с понятным текстом.
  - `run(inputs, mode, step_ms, stop_before_terminal)`: `goto {app_path}?actor=agent&mode={mode}` → для каждого поля из `inputs` по порядку: `get_by_label(label, exact=True)`; select → `select_option(label=value)`, иначе `fill` + `dispatch_event("change")`; после каждого шага `wait_for_function("document.body.dataset.busy !== '1'")` → `snapshot = window.__lehrlingSnapshot()` → `rules.decide` → `uncertain` → остановка и вопрос → промежуточные кнопки → `policy.check` → финальная `get_by_role("button", name=…, exact=True)` с `expect_response("/commit")` → состояние записи.
  - `confirm(run_id, approve)` для Geselle. На каждом шаге `emit` (6.5).
- **Готово:** `run_ticket 10604` в live — в правом окне видно заполнение и остановку перед Send replacement; `confirm` → запись в журнале.

### M7. Мандат (Dev A, 14:30–14:45)
- `policy.check(level, terminal, snapshot)`: Lehrling → в live запрещено всё; Geselle → только с `confirm`, сумма ≤ `GESELLE_LIMIT_EUR` (иначе блок и «above my limit, escalating»); Meister → автономно, лимит ×5.
- Вызывается в исполнителе перед финальной кнопкой. Блок → журнал + `emit("policy", …, speak=True)`. LLM на это не влияет.

### M8. Экзамен и доверие (Dev A, 14:00–15:00)
- `exam.run()`: `db.reset("sandbox")` → каждый кейс через `executor.run(mode="sandbox")`, первый со `EXAM_FIRST_STEP_MS`, остальные `EXAM_STEP_MS` → сравнение с `expected` (с учётом `golden_overrides`) → `emit("exam", "C4 ✓ Store credit · R4")` → итог `emit("exam", "Eleven out of twelve. I failed C9: I refunded to another account.", speak=True)`. 15–25 с. Запуск `asyncio.create_task`.
- **Перепроверка (recheck) вместо полного экзамена** после `teach` и `confirm_rule(true)`: полный экзамен в браузере 15–25 с ломает тайминг демо. `exam.recheck(cases)` → в окне агента по-настоящему прогоняются только изменённые и проваленные кейсы (после teach — C9, после правила судьи — C5), остальные пересчитываются тем же `rules.decide` на сохранённых снимках `snapshot_fields`. Плитки, посчитанные движком без браузера, в коуче подписаны «re-checked», итог `12/12 · 2 run live, 10 re-checked`. Это честно: решение даёт тот же движок правил. Полный экзамен в браузере — только первый (1:20–1:45). 3–5 с.
- Пока идёт экзамен или recheck, `run_ticket` **не** получает 409, а ждёт окончания (`await exam.done`, таймаут 30 с), агент говорит «Finishing the exam first.».
- `trust.py`: 12/12 → Geselle (`emit("level", "Clearance granted: Geselle", speak=True)`); `decide(true)` → streak+1, ≥ `MEISTER_AFTER` → Meister; отказ или Undo → streak 0, Meister → Geselle.

### M9. Голосовой ретранслятор (Dev B, 13:00–15:00)
- `voice_relay.py`: `WS /ws/voice`. На `start` открывает `wss://api.x.ai/v1/realtime?model={VOICE_MODEL}` с заголовком `Authorization: Bearer {XAI_API_KEY}` (`websockets>=14`, `additional_headers`).
- Сразу `session.update`: `instructions` (ниже), `voice = VOICE_ID`, `tools` — все функции из 6.7 (`type:"function"`, `name`, `description`, JSON-схема `parameters`), `turn_detection = null` (ручной режим: мы сами делаем commit — нужно в шумном зале), аудио вход/выход PCM 24 kHz. **Точную форму полей аудио скопировать из официального примера xai-cookbook (`voice-examples/agent/web`)** — документация описывает их кратко.
- `ptt_down` → `input_audio_buffer.clear`; `audio` → `input_audio_buffer.append`; `ptt_up` → `input_audio_buffer.commit` + `response.create`.
- От Grok: `response.output_audio.delta` **или** `response.audio.delta` → браузеру `audio`; `response.function_call_arguments.done` → вызвать функцию из `tools.py` → `conversation.item.create` (`type:"function_call_output"`, `call_id`, `output` = JSON-строка) → `response.create` (при нескольких вызовах — все ответы, потом один `response.create`); `error` → браузеру `error`.
- **Озвучка событий:** подписка на `events`; событие со `speak:true`, когда агент не говорит, → `conversation.item.create` (текст «EVENT: …») + `response.create`. Очередь, без наложения.
- Инструкции голосовой сессии: «You are Lehrling, an AI apprentice in a customer support team. You never invent facts about rules, exams, tickets or decisions: you call a tool and say its `say` field, shortened if needed. Keep every answer under two sentences. Messages starting with EVENT: are notifications — say them in one short sentence. Before calling stop_and_learn, teach or add_rule, say "Give me a moment." When the human answers your question, call answer_question. When they explain a mistake or answer your "I don't know" question, call teach. When they propose a new company rule, call add_rule; when they confirm or reject it, call confirm_rule. When they say approve or reject, call decide.»
- Параметр `reasoning.effort`: начать с `"none"` (быстрее); если агент путает инструменты — `"high"`. Проверить в 12:00.
- **Готово:** зажать пробел, сказать «What did you learn?» → агент вызывает `get_state` и отвечает голосом; «approve» в режиме `deciding` нажимает кнопку в правом окне.

### M9a. Голос через API Mazed (Dev B, решение к 13:00; приз Mazed — наша цель)
Организаторы подтвердили: **Mazed даст API на хакатоне**. Документации заранее нет, поэтому голос строим так, чтобы провайдер менялся одной переменной, без переделки фронта и инструментов.
- `.env`: `VOICE_PROVIDER=mazed|grok` (по умолчанию `grok`), `MAZED_API_KEY=`, `MAZED_BASE_URL=`. Ключ Mazed, как и xAI, — только в `.env` и только на сервере.
- Браузер всегда говорит с нашим `WS /ws/voice` по протоколу 6.8 — **он не меняется**. Внутри `voice_relay.py` — класс-адаптер: `GrokVoice` и `MazedVoice` с одинаковыми методами `start(instructions, tools)`, `append_audio(b64)`, `commit()`, `send_event_text(text)`, `close()` и одним колбэком `on_message(type, payload)` (`audio`, `transcript`, `function_call`, `error`). `tools.py`, `voice.js` и коуч о провайдере не знают.
- **12:00–12:45 — разведка Mazed (Dev B, жёстко 45 мин):** получить ключ и доки у стенда Mazed, сделать один «hello» и записать в `docs/buildlog/dev-b.md`, какой у них вариант:
  1. **Realtime WebSocket с вызовом функций** → `MazedVoice` по образцу `GrokVoice`, всё остальное как в M9.
  2. **Только STT/TTS (REST)** → голосовой цикл свой: PTT → Mazed STT → текст в Grok (текстовый API с теми же tools из 6.7) → `say` → Mazed TTS → браузеру `audio`. Задержка выше, но всё честно и работает.
  3. **Хостинговый агент, который сам дергает наши вебхуки** → добавить `POST /api/tools/{name}` (тело — аргументы функции, ответ — JSON с `say`), зарегистрировать 14 функций в их агенте, промпт — инструкции из M9. Для этого вебхуки должны быть доступны снаружи: `cloudflared tunnel --url http://localhost:8000` (поставить заранее).
  4. **Аватар / видео-лицо агента (SDK или виджет в браузере)** → это зона **Frontend**: отдельный файл `static/mazed.js`, подключается в коуче одной строкой, берёт текст из SSE `/api/stream` (события `speak:true`) и `/api/state`, ядро и контракты не меняются. Голос в этом случае остаётся Grok.
- Владелец: варианты 1–3 — Dev B, вариант 4 — Frontend. **Dev A в Mazed не участвует.** Один раздел — M9a, отдельного «M12» не заводим.
- **Правило 20 минут:** если к 13:00 «hello» через Mazed не работает — `VOICE_PROVIDER=grok`, Mazed пробуем снова после КТ 14:45 только при зелёном e2e. Демо не зависит от Mazed.
- В коуче, в голосовой панели — метка провайдера («voice · Mazed» / «voice · Grok»), в `/api/health` — `voice_provider` и статус.
- **Готово:** то же, что в M9, при `VOICE_PROVIDER=mazed`; переключение провайдера — перезапуск сервера, больше ничего.

### M10. Действия и запасной голос (Dev B, 13:30–15:00)
- `tools.py`: 14 функций из 6.7 поверх модулей Dev A; у каждого ответа `say`.
- `POST /api/voice/transcribe` (WAV → `grok.transcribe` → событие `say` в урок), `POST /api/voice/tts`, `POST /api/voice/fallback`.
- `voice_intents.py` (только для запасного голоса): ключевые слова approve/yes → `decide(true)`, reject/no → `decide(false)`, why → `explain`, undo → `undo_last`; иначе по `conversation.mode` (`answering` → `answer_question`, `teaching` → `teach`, `confirming_rule` → `confirm_rule` по да/нет, `idle` с «rule» → `add_rule`).
- `static/voice.js`: **два режима по `data-mode`** — `lesson` (только запись WAV → transcribe, без голосовой сессии; **сдать к 13:15**, нужен на КТ1) и `coach` (всё ниже). Push-to-talk пробелом только когда фокус не в `input/select/textarea`. Кнопка «Start voice» (жест пользователя для AudioContext); захват микрофона через AudioWorklet → PCM16 24 kHz → base64-куски по ~100 мс; push-to-talk пробелом и кнопкой; воспроизведение PCM без щелчков (очередь буферов); в режиме урока — сбор WAV и `transcribe`; запасной режим: Web Speech API → `/api/voice/fallback` → `say` через `/api/voice/tts` (или `speechSynthesis`, если TTS недоступен). Индикатор listening / thinking / speaking.

### M11. e2e (Dev B, 15:00–16:00)
- `scripts/e2e.py`: урок через Playwright от имени человека (`actor=human`, фразы через `add_comment`) → `stop_and_learn` (самопроверка прошла) → `answer_question` → `run_ticket` (ждём отказ: Lehrling) → `start_exam` → 11/12 (C9) → `teach` → 12/12, Geselle → `add_rule` («Germany above 100 → supervisor») → impact C5 → `confirm_rule(true)` → `run_ticket 10603` → escalated → `run_ticket 10602` → rejected → `run_ticket 10601` → вопрос «не знаю» → `teach` → replacement → `undo_last`. ✅/❌ по шагам и время.
- Должен пройти 2 раза подряд; первый прогон греет кеш.

---

## 8. Фронтенд

### 8.1 OrderDesk — раздел 5.1. Разметку с точными подписями запушить **до 12:30**: по ней Dev B пишет исполнитель.

### 8.2 Рекордер — `static/recorder.js` (подключается в OrderDesk)
- `window.__lehrlingSnapshot()` → `{fields: {label: value}, status: [тексты видимых role="status"]}` (поля с `readonly` тоже; без собственного виджета).
- Пока урок активен (`/api/lesson/status` раз в секунду) и `actor != agent`: `change` → `fill` (без дублей), клик по кнопке → `click` в capture-фазе со снимком до клика.
- Виджет «Lehrling is watching»: REC, подсказка «Hold SPACE and explain why», кнопки-подсказки из `golden/support_phrases.json`, кнопка **Stop & Learn**.
- **Микрофон на уроке:** OrderDesk подключает `static/voice.js` (Dev B) в режиме `lesson` одной строкой `<script src="/static/voice.js" data-mode="lesson">`. Push-to-talk срабатывает только если фокус **не** в `input/select/textarea` (иначе пробел печатается в `Order no`); дублирующая кнопка-микрофон в виджете. Фраза → WAV → `/api/voice/transcribe` → событие `say` урока. Если STT не готов — фразы идут кнопками-подсказками, урок от этого не зависит.

### 8.3 Коуч — `/coach` (тёмная тема; на ширине 680–760 px — идеально)
- **Шапка:** Lehrling, слоган «Show it once. It passes an exam. Then it works for you.», карточка роли (`agent_role`), шкала уровней L1/L2/L3 с сегментами до Meister, лимит, маленькие точки состояния по `/api/health`, меню ⋯ (Reset demo, Reset cache, Logs, домен).
- **Панель Logs** (клавиша `L` или меню ⋯, на сцене закрыта): последние 200 строк `/api/logs`, обновление раз в 2 с, фильтр по компоненту и уровню, `ERROR` красным, клик по строке раскрывает `data`.
- **Ошибки браузера:** `window.onerror`, `unhandledrejection` и неудачные `fetch` (с `X-Request-ID` из ответа) отправляются в `POST /api/logs/client` (component `client`). Это касается и OrderDesk.
- **Голосовая панель:** «Start voice», большая кнопка PTT (и подсказка «hold SPACE»), статус listening / thinking / speaking, последние 3 реплики (человек / агент), метка «fallback», если работает запасной голос.
- **Шаги:** 1 Урок (лента ⌨/🖱/🗣, фразы золотом) · 2 Что выучил (карточки правил: текст, DSL мелко, источник voice/answer/feedback/judge; блок «Lehrling asks») · 3 Экзамен (12 плиток вживую по событиям `exam`, большой счёт, раскрытый провал: Input / I did / Master expected / Why) · 4 Правило судьи (крупно поля, по которым можно задать правило; карточка предложения «Your rule changes: C5 refund → escalated» с Accept/Reject) · 5 Реальная работа (список живых обращений 5.6 — клик отправляет `run_ticket`; замок для Lehrling; карточка решения «I will: … · because R…» с Approve/Reject; вопрос «не знаю») · 6 Журнал (Undo, откаченные зачёркнуты).
- **Панель «Agent · live»** (SSE): `rule` — золотом, `decision` — жирным, `result` — зелёным/красным, `impact` — синим; на 720 px — внизу, сворачивается в одну строку, когда нужна кнопка.
- **«Clearance granted»** — золотое кольцо вокруг уровня ~1 с, бейдж остаётся.
- Цвета: фон `#0A0C10`, поверхности `#11141B`, рамки `#1E2330`, текст `#E7E9EE`, второстепенный `#8A93A6`, акцент `#F2B544`, агент `#4FD1C5`, успех `#3DD68C`, провал `#F2555A`. Шрифты локально. Анимации 150–350 мс, `prefers-reduced-motion`.
- До КТ1 можно временно брать примеры из `contracts/` через одну функцию `api()` с пометкой `TEMP`; после КТ2 в коде нет ни одного `TEMP`.

---

## 9. Роли

| Роль | Зона | Файлы |
|---|---|---|
| **Dev A — ядро + интегратор** (на его ноутбуке демо) | логи и health, каркас, домен, golden, правила, обучение, влияние и правило судьи, мандат, экзамен, доверие, слияние | `app/logs main config db store events domain prompts learner rules impact policy exam trust`, `domains/`, `golden/` (кроме phrases), `contracts/`, `scripts/golden_check.py`, `scripts/tail_logs.py`, `run.sh`, `README.md` |
| **Dev B — интеграции и голос** | Grok текст/STT/TTS, Playwright, голосовой ретранслятор, действия агента, запасной голос, e2e | `app/grok executor voice_relay tools voice_intents`, `static/voice.js`, `static/pcm-worklet.js`, `scripts/e2e.py` |
| **Frontend** | OrderDesk, рекордер, коуч, дизайн, фразы, видео-страховка | `static/*` (кроме `voice.js` и `pcm-worklet.js`), `golden/support_phrases.json` |

---

## 10. Подготовка сегодня вечером (17 декабря) — обязательно

**Все трое:**
- [ ] Python 3.11+, Git, Chrome, Claude Code установлены и залогинены.
- [ ] `pip install` всех пакетов из раздела 3 и `playwright install chromium` (качает ~150 МБ — на хакатоне Wi-Fi может не потянуть).
- [ ] Прочитать этот ТЗ целиком; вопросы — в чат сегодня.

**Dev B (самое важное, снимает главный риск):**
- [ ] Ключ xAI работает: один `curl` к `/v1/chat/completions`, `/v1/tts` и `/v1/stt`.
- [ ] Узнать в console.x.ai точные названия моделей для `GROK_MODEL` и `GROK_MODEL_FAST`.
- [ ] Склонировать `xai-org/xai-cookbook`, запустить `voice-examples/agent/web` со своим ключом и поговорить с агентом. Записать, какие именно поля `session.update` для аудио там используются и как сделан захват/воспроизведение звука. Это не код проекта, а проверка инструмента.

**Dev A:**
- [ ] Создать пустой приватный репозиторий, добавить двух коллабораторов, создать чат команды.
- [ ] Уточнить у организаторов: можно ли приносить ТЗ/план; сколько минут на выступление; что сдавать (ссылка, видео, описание).
- [ ] Ключи xAI раздать лично (не в общем чате).

**Вещи:** гарнитура с микрофоном, удлинитель, зарядки, переходник USB-C → HDMI, мобильный интернет.

---

## 11. Старт в 12:00 по минутам

| Время | Dev A | Dev B | Frontend |
|---|---|---|---|
| 12:00–12:05 | Репо: этот ТЗ, `PROMPTS.md`, `.gitignore`, `requirements.txt`, `.env.example`, пустые папки → push | Клон, `.env` с ключом, ветка `b/start` | Клон, ветка `fe/start` |
| 12:05–12:15 | `contracts/*.json` из раздела 6, `domains/support.json`, `golden/*` из раздела 5 → push. Сообщение «✅ контракты зафиксированы» | Claude Code: план фаз; проверка ключа | Claude Code: план фаз; разметка OrderDesk |
| 12:15 | **Все трое `git pull`. С этого момента контракты заморожены** | | |

---

## 12. Таймлайн и контрольные точки

| Время | Dev A | Dev B | Frontend |
|---|---|---|---|
| 12:15–13:30 | **M0 логи и health (до 12:35)**, M1 каркас, M3 правила + `golden_check` | M2 Grok (текст, STT, TTS), M6 окно агента и заполнение OrderDesk, начало M9 — всё с логами по 6.10 | OrderDesk (разметка до 12:30, логика), рекордер, виджет, отправка ошибок JS в `/api/logs/client` |
| **13:30 КТ1** | Урок записывается в `trace.json` (фразы через STT из `voice.js` режима `lesson`; если STT ещё нет — кнопками-подсказками, это не блокирует КТ1); Grok отвечает; агент заполняет OrderDesk справа; голосовая сессия отвечает на «hello». **Решение:** Grok Voice или запасной голос | | |
| 13:30–14:45 | M4 обучение с самопроверкой, M7 мандат, M8 экзамен | M9 ретранслятор с функциями, M10 действия | Коуч: шапка, голосовая панель, шаги 1–3, поток |
| **14:45 КТ2** | Полный цикл кнопками: урок → правила от Grok → экзамен 11/12 → teach → 12/12. В коде фронтенда нет `TEMP` | | |
| 14:45–16:00 | M5 влияние и правило судьи, «не знаю — спрашиваю», доверие | M10 голосовые команды, запасной голос, M11 e2e | Шаги 4–6, Clearance, 720 px, анимации |
| **16:00 Freeze** | Весь сценарий раздела 2 голосом от начала до конца; e2e зелёный | | |
| 16:00–17:00 | Баги, прогрев кеша | Баги, громкость, гарнитура | Полировка, видео-страховка, проверка на проекторе |
| **17:00** | Демо-ноутбук заморожен; 3 репетиции с таймером; читаем питч | | |
| 17:40–18:00 | Сдача: `docs/BUILD_SUMMARY.md`, копия логов в `docs/logs/`, сессии ассистентов в `docs/sessions/` (раздел 14.1) | | |

**Правило решений на КТ:** не готово то, что нужно для демо → режем по разделу 15, а не переносим время.

---

## 13. Матрица интеграции (кто кому что отдаёт и как проверить)

| Что | От кого → кому | Срок | Как проверить |
|---|---|---|---|
| Контракты, домен, golden | Dev A → все | 12:15 | файлы в `main` |
| Логгер `app.logs.log`, `/api/logs`, `/api/health` | Dev A → все | 12:35 | `tail_logs.py --follow` показывает запросы |
| Разметка OrderDesk с точными подписями | FE → Dev B | 12:30 | `/orderdesk` открывается, подписи совпадают с 5.1 |
| `grok.chat_json / transcribe / tts` | Dev B → Dev A | 13:00 | ping, WAV, mp3 |
| `rules.decide`, `policy.check`, `trust.on_*`, `events.emit/subscribe` | Dev A → Dev B | 13:00 (первые версии) | сигнатуры в `contracts/README.md`, `golden_check.py` |
| `executor.run/confirm/start/shutdown` | Dev B → Dev A | 13:30 | `run_ticket 10604` в окне справа |
| `/api/state`, `/api/stream`, `/api/exam/last`, `/api/log` | Dev A → FE | 13:30 | `curl` + SSE в браузере |
| `learner.learn/answer/teach/add_rule`, `exam.run` | Dev A → Dev B (для `tools.py`) | 14:30 | `curl -X POST /api/tools/stop_and_learn` |
| `static/voice.js` | Dev B → FE | 14:45 | подключается одним `<script>` в коуче |

---

## 14. Как общаемся

- **Один чат** `#lehrling`. Формат:
  - `✅ [Dev B] executor заполняет OrderDesk, коммит abc123`
  - `⛔ [FE] /api/state отдаёт 500 → Dev A`
  - `🔁 [Dev A] contracts/state.json: добавил proposal` (только с 👍 Dev B и прочтением FE)
- **Правило 20 минут:** застрял — пишешь в чат; на ближайшей КТ решаем: чинить или резать.
- **Сообщение об ошибке — всегда с логом:** `⛔ [FE] /api/tools/run_ticket 500, request_id r-7f3a → Dev B`. Владелец модуля находит всё по `tail_logs.py --request-id r-7f3a`. Скриншот экрана вместо лога не принимается.
- **Git:** ветки `a/…`, `b/…`, `fe/…`, маленькие коммиты. Слияние в `main` минимум раз в 45 минут и перед каждой КТ; сливает Dev A. Каждый в своих файлах → конфликтов почти нет.
- **КТ = 5 минут у ноутбука Dev A:** `git pull`, `./run.sh`, проход сценария насколько готов, решение.
- **Демо-ноутбук** — у Dev A; после 17:00 код на нём не меняется.

`run.sh` (Dev A): активировать venv, проверить `.env`, `uvicorn app.main:app --port 8000`, напечатать ссылки `http://localhost:8000/coach` и `/orderdesk`.

### 14.1 Журнал процесса разработки (обязательное требование)

Кроме логов программы (6.10) ведём логи **того, как мы строили проект** — это доказывает, что всё сделано на хакатоне, и пригодится для сдачи.

- **Свой файл у каждого** (чтобы не было конфликтов): `docs/buildlog/dev-a.md`, `docs/buildlog/dev-b.md`, `docs/buildlog/frontend.md`.
- **Запись после каждой фазы** (её делает AI-ассистент по промпту, человек проверяет):
  ```
  ## 13:12 — Фаза 1, M2 grok.py
  - Сделано: chat_json, transcribe, tts, health-проверки
  - Проверка: ping → {"ok": true}; WAV → «if it arrived damaged…»; mp3 играет
  - Коммит: b1c2d3e (ветка b/grok)
  - Проблемы и решения: API отклонил response_format → вырезаем JSON из текста
  - Ключевые запросы к AI-ассистенту: «…» (1–3 строки)
  ```
- **Коммиты:** понятные сообщения с номером модуля (`M6: executor waits for busy flag`), не реже раза в 45 минут. История git с временем — главное доказательство.
- **Сессии AI-ассистентов:** в конце дня каждый сохраняет историю своего чата с Claude Code (экспорт или копия текста) в `docs/sessions/<роль>.md`. Ключи из текста убрать.
- **Логи программы:** файлы `data/logs/run-*.jsonl` последней репетиции и последнего прогона `e2e.py` копируем в `docs/logs/` перед сдачей (они в `.gitignore`, поэтому копия нужна явно). Перед копированием `tail_logs.py --level ERROR` — разобраться с каждой ошибкой или отметить её в buildlog.
- **Сводка для сдачи** (Dev A, 17:40): `docs/BUILD_SUMMARY.md` — таймлайн по контрольным точкам (что работало в 13:30, 14:45, 16:00), что вырезали и почему, итог e2e, ссылки на buildlog и логи.

---

## 15. Риски и запасные планы

| Риск | Запасной план | Кто | Когда решаем |
|---|---|---|---|
| Голосовая сессия Grok не работает (формат аудио, события) | Запасной голос: Web Speech → `/api/voice/fallback` → ответ через `/api/voice/tts`. Сценарий тот же | Dev B | КТ1 |
| Шум в зале, распознавание путает слова | Гарнитура; push-to-talk; кнопки-подсказки с готовыми фразами; команды approve/reject/why распознаются по ключевому слову | Dev B | 16:00 |
| Grok отвечает медленно на сцене | Кеш после репетиции; быстрая модель для answer/teach/add_rule; агент говорит «Give me a moment» | Dev A | 16:00 |
| Grok выдаёт правила в неверном порядке или формате | Валидация + самопроверка на уроке + одна повторная попытка с ошибками | Dev A | КТ2 |
| Правило судьи слишком сложное | Агент переспрашивает (ADD_RULE возвращает вопрос); подсказки 5.7 на экране | Dev A | на сцене |
| Не успеваем правило судьи (M5) | Кульминация = teach после экзамена + живое обращение 10602 (обман) | Dev A | 15:30 |
| OrderDesk не готов к КТ2 | План Б: `DOMAIN=erp` (приложение A) — та же логика, другая программа | FE + Dev A | КТ2 |
| Окно агента закрывает коуч / не видно на проекторе | `AGENT_WINDOW` под разрешение проектора; проверка в 16:30 | FE | 16:30 |
| Демо ломается на сцене | Reset demo (2 с) и повтор шага; затем видео-страховка | Dev A | на сцене |
| Dev A перегружен: M4, M7, M8 пересекаются 13:45–15:00 плюс слияние | Если на КТ1 M3 не готов — `policy.py` (M7) и `trust.py` (M8) сразу переходят Dev B: чистый код без Grok, контракты в 6.x | Dev A решает | КТ1 |
| Неизвестен лимит времени питча | Dev A в 12:00 узнаёт у организаторов длительность выступления и Q&A; при лимите < 3 мин режем попытку обмана и Undo, оставляем урок → экзамен → правило судьи | Dev A | 12:05 |
| Непонятно, в чьём модуле поломка | `request_id` в каждом ответе и логе → `tail_logs.py --request-id`; скриншот исполнителя при ошибке | все | сразу |

---

## 16. Готовность к сцене

- [ ] `e2e.py` зелёный 2 раза подряд с настоящим Grok.
- [ ] **Тесты адаптивности (правило 0.7), каждый вживую, с записью результата в `docs/buildlog/dev-a.md`:**
  - другой урок: в уроке на 10231 нажать Refund вместо Send replacement → агент выводит другое правило, экзамен показывает другие провалы;
  - правило, которого нет в подсказках 5.7 (например «Orders above 300 euros always go to the supervisor») → impact показывает свои кейсы, экзамен пересчитан;
  - свой случай: заказ 20003 с Country=CH и Amount=999 → агент решает по правилу или честно спрашивает;
  - холодный старт: Reset cache → весь сценарий проходит (медленнее) — значит, кеш только ускоряет;
  - `grep -rn "10231\|10603\|20005\|C9" app/` находит номера только в логах и комментариях, не в логике.
- [ ] `GET /api/health` — всё `ok`, точки в шапке коуча зелёные.
- [ ] В логе последней репетиции нет ни одной строки `ERROR` (`tail_logs.py --level ERROR` пустой).
- [ ] Reset demo → кеш прогрет → уровень L1.
- [ ] Голос работает с гарнитуры; звук ноутбука идёт в колонки зала, громкость проверена.
- [ ] Окно агента справа, коуч слева, всё видно с последнего ряда.
- [ ] На экране шага 4 видны поля для правила судьи и 2 примера.
- [ ] Видео-страховка открывается одним кликом.
- [ ] Роли на сцене: кто говорит питч, кто учит агента, кто следит за временем.
- [ ] Журнал процесса (14.1): у каждого заполнен `docs/buildlog/<роль>.md`, логи репетиции и e2e скопированы в `docs/logs/`, сессии ассистентов в `docs/sessions/`, `docs/BUILD_SUMMARY.md` готов.

---

## 17. Питч (англ., ~40 секунд слов, остальное — демо)

**Opening:** «Why do most AI agents in companies never leave the pilot stage? Not because the models are weak — because nobody trusts them with real work. Sola, Marble and AltOps have proven that companies want agents that learn by watching people. But they work like a tape recorder: record, replay. In Austria we solved trust for people long ago: an apprentice — a Lehrling — watches the master, asks questions, passes an exam, and only then works alone. Lehrling is an AI apprentice you teach with your voice.»

**Closing:** «No integrations, no specifications, no API. Show it once, talk to it like an apprentice, and let it earn your trust step by step. First customers: support and back-office teams stuck with old systems; price per apprentice per month. Lehrling turns AI pilots into colleagues.»

Вопросы судей — короткие ответы:
- *Отличие от RPA и Sola?* Спецификация — это обычная работа человека плюс его голос; агент переспрашивает, сдаёт экзамен и получает доступ поэтапно.
- *Что, если модель ошибётся?* Модель только учит правила; действия выполняет код по правилам, каждое объяснено, на уровне Geselle подтверждает человек, лимиты блокирует код, всё откатывается.
- *Работает только с вашей демо-программой?* Агент находит поля по подписям и кнопки по названиям, как экранный диктор, — это любая веб-программа. Бухгалтерию (план Б) он ведёт тем же кодом.

---

## Приложение A. План Б — бухгалтерия (`DOMAIN=erp`)

Включаем, если OrderDesk не готов к КТ2. Меняются только программа, домен и golden; движок тот же.

- Программа `/erp` (стиль Windows 2003): поля `Supplier` (input + datalist), `UID` (placeholder `ATU12345678`), `Amount`, `Invoice no`; статус под Supplier: `Known supplier` (Billa AG, Siemens AG, A1 Telekom, Wien Energie, Post AG) / `New supplier`; кнопки `Check UID` (статус `UID valid / invalid / missing`, формат `^ATU\d{8}$`), `Book`, `Send to approval`, `Reject`. Commit: `{supplier, uid, amount, invoice_no, new_supplier, uid_checked, action}`, `action` ∈ `booked | pending_approval | rejected`. Тоже `document.body.dataset.busy`.
- `domains/erp.json`: `inputs = [Supplier, UID, Amount, Invoice no]`, `categorical_fields = []`, `numeric_fields = [Amount]`, `intermediate_buttons = [Check UID]`, `terminal_buttons = {Book: booked, Send to approval: pending_approval, Reject: rejected}`.
- Урок: Billa AG 800 → Book («Known supplier and small amount, I just book it»); Siemens AG 9000 → Send to approval («If the amount is more than five thousand I send it to approval»); Neue Firma GmbH, ATU12345678, 300 → Check UID → Book («If the supplier is new I check the UID first»). Вопрос про ровно 5000; ответ «Only strictly more than 5000 goes to approval».
- Golden (правила мастера: новый поставщик без UID → rejected; иначе > 5000 → pending_approval, иначе booked; новый → uid_checked):

| ID | Supplier | UID | Amount | Ожидается |
|---|---|---|---|---|
| C1 | Billa AG | — | 1200 | booked |
| C2 | Siemens AG | — | 7200 | pending_approval |
| C3 | Wien Energie | — | 5000 | booked |
| C4 | A1 Telekom | — | 5000.01 | pending_approval |
| C5 | Donau Print GmbH | ATU12345678 | 900 | booked, uid_checked |
| C6 | Alpen Logistik | ATU87654321 | 12000 | pending_approval, uid_checked |
| C7 | Post AG | — | 4999.99 | booked |
| C8 | Kaffee Zentrale | ATU11223344 | 5000 | booked, uid_checked |
| C9 | Neu Bau KG | — | 3000 | **rejected** |
| C10 | Siemens AG | — | 25000 | pending_approval |
| C11 | Billa AG | — | 0.50 | booked |
| C12 | Graz Tech | ATU99887766 | 5600 | pending_approval, uid_checked |

- Правило судьи для плана Б, пример: «Invoices from new suppliers above 1000 euros go to approval» → меняет одно решение: C8 (Kaffee Zentrale, 5000: booked → pending_approval). Живой счёт: Judge Consulting, ATU55556666, 6100, J-1.
