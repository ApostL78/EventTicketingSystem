<p align="center">
  <img src="docs/assets/banner.png" alt="Event Ticketing System — Project Preview" width="100%"/>
</p>

<h1 align="center">🎫 Event Ticketing System 🎫</h1>

<p align="center">
  <a href="https://readme-typing-svg.demolab.com">
    <img src="https://readme-typing-svg.demolab.com?font=Fira+Code&weight=600&size=22&duration=3000&pause=1000&color=0891B2&center=true&vCenter=true&width=700&lines=Atomic+Seat+Locking+%7C+Zero+Double-Sells;Auto-Expiring+Reservations+via+RabbitMQ;Real-time+Admin+Dashboard+%7C+247%2B+Tests;Built+for+High+Concurrency+%E2%9A%A1" alt="Typing SVG"/>
  </a>
</p>

<p align="center">
  <a href="https://www.python.org/downloads/"><img src="https://img.shields.io/badge/python-3.14+-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python 3.14+"/></a>
  <a href="https://fastapi.tiangolo.com"><img src="https://img.shields.io/badge/FastAPI-0.128+-009688?style=for-the-badge&logo=fastapi&logoColor=white" alt="FastAPI"/></a>
  <a href="https://www.postgresql.org"><img src="https://img.shields.io/badge/PostgreSQL-16-4169E1?style=for-the-badge&logo=postgresql&logoColor=white" alt="PostgreSQL 16"/></a>
  <a href="https://www.rabbitmq.com"><img src="https://img.shields.io/badge/RabbitMQ-3.13-FF6600?style=for-the-badge&logo=rabbitmq&logoColor=white" alt="RabbitMQ"/></a>
  <a href="https://www.docker.com"><img src="https://img.shields.io/badge/Docker-Compose-2496ED?style=for-the-badge&logo=docker&logoColor=white" alt="Docker"/></a>
</p>

<p align="center">
  <img src="https://skillicons.dev/icons?i=python,fastapi,docker,postgres,rabbitmq,bash&theme=dark" alt="Tech Stack Icons"/>
</p>

<div align="center">
<details>
<summary><strong>📑 Navigation</strong></summary>
<br>
<a href="#-the-problem">The Problem</a> · <a href="#-technical-highlights">Technical Highlights</a> · <a href="#-architecture">Architecture</a> · <a href="#-prerequisites">Prerequisites</a> · <a href="#-getting-started">Getting Started</a> · <a href="#-api-reference">API Reference</a> · <a href="#-environment-variables">Environment Variables</a> · <a href="#-testing">Testing</a> · <a href="#-project-structure">Project Structure</a> · <a href="#-roadmap">Roadmap</a> · <a href="#-contributing">Contributing</a>
</details>
</div>

<!-- ═══════════════════════════════════════════════════════════ -->

<a id="-the-problem"></a>
<img src="https://capsule-render.vercel.app/api?type=soft&color=0:0d1117,50:7f1d1d,100:dc2626&height=80&section=header&text=The%20Problem&fontSize=22&fontColor=ffffff&fontAlignY=42&desc=Why%20traditional%20ticketing%20fails%20under%20load&descSize=11&descColor=fca5a5&descAlignY=64&animation=fadeIn" width="100%" alt="The Problem"/>

<p align="center">
  <a href="https://readme-typing-svg.demolab.com">
    <img src="https://readme-typing-svg.demolab.com?font=Fira+Code&weight=700&size=20&duration=2500&pause=2000&color=FF6B6B&center=true&vCenter=true&width=500&height=35&lines=10%2C000+users.+500+seats.+One+click.;Two+users.+Same+seat.+Who+wins%3F;Race+conditions+destroy+trust.;We+solved+this.+For+real." alt="Problem Statement"/>
  </a>
</p>

Traditional ticket systems break under concurrent load — two users buy the same seat, overselling happens, money gets refunded, trust is lost. This project solves the *hardest problem* in event ticketing: **guaranteeing that no two users can ever book the same seat**, even under extreme concurrency — without sacrificing performance.

<!-- ═══════════════════════════════════════════════════════════ -->

<a id="-technical-highlights"></a>
<img src="https://capsule-render.vercel.app/api?type=soft&color=0:0891b2,50:4f46e5,100:6366f1&height=80&section=header&text=Technical%20Highlights&fontSize=22&fontColor=ffffff&fontAlignY=42&desc=What%20makes%20this%20system%20tick&descSize=11&descColor=c7d2fe&descAlignY=64&animation=fadeIn" width="100%" alt="Technical Highlights"/>

<table>
<tr>
<td width="33%" valign="top">

<img src="https://readme-typing-svg.demolab.com?font=Fira+Code&weight=700&size=15&duration=2000&pause=999999&color=FF6B6B&vCenter=true&repeat=false&width=280&height=24&lines=%F0%9F%94%92+Atomic+Row-Level+Locking" alt="Atomic Row-Level Locking"/>

PostgreSQL `SELECT ... FOR UPDATE NOWAIT` ensures that only **one transaction** can touch a seat at a time. No race conditions. No double-sells. Ever.

</td>
<td width="33%" valign="top">

<img src="https://readme-typing-svg.demolab.com?font=Fira+Code&weight=700&size=15&duration=2000&pause=999999&color=FF9F43&vCenter=true&repeat=false&width=280&height=24&lines=%E2%8F%B1%EF%B8%8F+Auto-Expiry+Mechanism" alt="Auto-Expiry Mechanism"/>

Reserved but unpaid? A delayed message fires through RabbitMQ after a configurable timeout, and the **Expiry Worker** automatically releases the seat back to the pool.

</td>
<td width="33%" valign="top">

<img src="https://readme-typing-svg.demolab.com?font=Fira+Code&weight=700&size=15&duration=2000&pause=999999&color=54A0FF&vCenter=true&repeat=false&width=290&height=24&lines=%F0%9F%93%8A+Real-time+Admin+Dashboard" alt="Real-time Admin Dashboard"/>

SQLAdmin-powered panel with live stats: tickets sold, seats by status, event management — all behind JWT-authenticated RBAC.

</td>
</tr>
</table>

**And also:**

- 🔑 **Idempotency Keys** — Safe retries on network failures. Same request = same result, guaranteed.
- 🧱 **Clean Architecture** — Service → Repository → ORM layering with full async dependency injection.
- 🛡️ **Security-first** — bcrypt password hashing, JWT Bearer auth, timing-attack-safe verification.
- 🧪 **247+ tests** — Unit, integration, concurrency, and security tests with pytest-asyncio.

<!-- ═══════════════════════════════════════════════════════════ -->

<a id="-architecture"></a>
<img src="https://capsule-render.vercel.app/api?type=soft&color=0:0d1117,50:164e63,100:0891b2&height=80&section=header&text=Architecture&fontSize=22&fontColor=ffffff&fontAlignY=42&desc=How%20the%20pieces%20fit%20together&descSize=11&descColor=a5f3fc&descAlignY=64&animation=fadeIn" width="100%" alt="Architecture"/>

```
app/
├── api/v1/endpoints/     # FastAPI route handlers
├── admin/                # SQLAdmin panel + dashboard
├── core/                 # Config, DB engine, security, messaging
├── models/               # SQLAlchemy ORM models
├── repositories/         # Data access layer (raw SQL/ORM queries)
├── schemas/              # Pydantic request/response DTOs
├── services/             # Business logic layer
├── workers/              # RabbitMQ background consumers
└── main.py               # Application entrypoint + lifespan
```

### Data Flow Diagram


```mermaid
flowchart TB
    subgraph Client
        U[User]
    end

    subgraph Application [FastAPI Application]
        API[API Gateway /api/v1]
        SVC[Ticket Service]
        REPO[Ticket Repository]
    end

    subgraph Database [PostgreSQL 16]
        DB[(tickets)]
        LOCK[FOR UPDATE NOWAIT]
    end

    subgraph MessageBroker [RabbitMQ]
        EX[ticket_events exchange]
        Q[reservations.expiry queue]
    end

    subgraph Background [Expiry Worker]
        W[Background Consumer]
    end

    subgraph AdminPanel [Admin Panel]
        ADM[SQLAdmin Dashboard]
    end

    U -- "POST /tickets/reserve + Idempotency-Key" --> API
    API --> SVC
    SVC --> REPO
    REPO -- "Atomic Lock" --> LOCK
    LOCK --> DB
    SVC -- "Publish delayed message" --> EX
    EX -- "After timeout" --> Q
    Q --> W
    W -- "release_seat_if_reserved" --> DB
    ADM -- "Force release / Stats" --> DB

    style LOCK fill:#ff6b6b,stroke:#c0392b,color:#fff
    style EX fill:#ff9f43,stroke:#e67e22,color:#fff
    style DB fill:#54a0ff,stroke:#2e86de,color:#fff
    style W fill:#5f27cd,stroke:#341f97,color:#fff
```

### Ticket State Machine

```mermaid
stateDiagram-v2
    [*] --> AVAILABLE : Seat created

    AVAILABLE --> RESERVED : reserve_seat()

    RESERVED --> SOLD : confirm_booking()
    RESERVED --> AVAILABLE : cancel_reservation()
    RESERVED --> AVAILABLE : Expiry Worker auto-release
    RESERVED --> AVAILABLE : Admin force release

    SOLD --> [*]
```

<!-- ═══════════════════════════════════════════════════════════ -->

<a id="-prerequisites"></a>
<img src="https://capsule-render.vercel.app/api?type=soft&color=0:1a1b4b,100:374151&height=60&section=header&text=Prerequisites&fontSize=22&fontColor=ffffff&fontAlignY=50&animation=fadeIn" width="100%" alt="Prerequisites"/>

| Tool | Version | Purpose |
|------|---------|---------|
| [Docker](https://docs.docker.com/get-docker/) | 20.10+ | Containerization |
| [Docker Compose](https://docs.docker.com/compose/) | v2+ | Service orchestration |
| [Python](https://www.python.org/downloads/) | 3.14+ | Local development (optional) |
| [Git](https://git-scm.com/) | 2.x | Version control |

<!-- ═══════════════════════════════════════════════════════════ -->

<a id="-getting-started"></a>
<img src="https://capsule-render.vercel.app/api?type=soft&color=0:0d1117,50:064e3b,100:059669&height=80&section=header&text=Getting%20Started&fontSize=22&fontColor=ffffff&fontAlignY=42&desc=Up%20and%20running%20in%2060%20seconds&descSize=11&descColor=a7f3d0&descAlignY=64&animation=fadeIn" width="100%" alt="Getting Started"/>

### 1. Clone the repository

```bash
git clone https://github.com/your-username/EventTicketingSystem.git
cd EventTicketingSystem
```

### 2. Configure environment

```bash
cp .env.example .env
```

> [!IMPORTANT]
> You **must** change `SECRET_KEY` and all passwords before deploying to production. The defaults are for local development only.

<details>
<summary>📄 <strong>Click to see .env.example</strong></summary>

```env
# ── Database ──────────────────────────────────────
POSTGRES_SERVER=localhost
POSTGRES_USER=ticketing
POSTGRES_PASSWORD=secretpassword
POSTGRES_DB=ticketing_db
DB_PORT=5432

# ── RabbitMQ ──────────────────────────────────────
RABBITMQ_HOST=localhost
RABBITMQ_PORT=5672
RABBITMQ_USER=guest
RABBITMQ_PASSWORD=guest

# ── Security ──────────────────────────────────────
SECRET_KEY=your-super-secret-key-change-me
ACCESS_TOKEN_EXPIRE_MINUTES=30

# ── Admin ─────────────────────────────────────────
ADMIN_USERNAME=admin
ADMIN_PASSWORD=adminpassword

# ── Reservations ──────────────────────────────────
RESERVATION_EXPIRY_MINUTES=15

# ── Debug ─────────────────────────────────────────
DEBUG=false
```

</details>

### 3. Launch everything (one command)

> [!TIP]
> This single command spins up PostgreSQL, RabbitMQ, and the Expiry Worker — fully configured and health-checked.

```bash
docker-compose up -d
```

| Service | Port | Description |
|---------|------|-------------|
| `db` | `5432` | PostgreSQL 16 with healthcheck |
| `rabbitmq` | `5672` / `15672` | RabbitMQ + Management UI |
| `expiry-worker` | — | Background reservation expiry consumer |

### 4. Run the API server (local dev)

```bash
pip install -e .[dev]
alembic upgrade head
uvicorn app.main:app --reload
```

The API is live at **http://localhost:8000** 🎉

<p align="center">
  <a href="https://readme-typing-svg.demolab.com">
    <img src="https://readme-typing-svg.demolab.com?font=Fira+Code&size=14&duration=2500&pause=1500&color=059669&center=true&vCenter=true&width=420&height=24&lines=Swagger+UI+%E2%86%92+localhost%3A8000%2Fdocs;Admin+Panel+%E2%86%92+localhost%3A8000%2Fadmin;RabbitMQ+UI+%E2%86%92+localhost%3A15672;Health+Check+%E2%86%92+localhost%3A8000%2Fhealth" alt="Available endpoints"/>
  </a>
</p>

<!-- ═══════════════════════════════════════════════════════════ -->

<a id="-api-reference"></a>
<img src="https://capsule-render.vercel.app/api?type=soft&color=0:1e3a8a,50:1d4ed8,100:0891b2&height=80&section=header&text=API%20Reference&fontSize=22&fontColor=ffffff&fontAlignY=42&desc=Interactive%20docs%20included&descSize=11&descColor=bae6fd&descAlignY=64&animation=fadeIn" width="100%" alt="API Reference"/>

Once the server is running, explore the full interactive documentation:

| Interface | URL |
|-----------|-----|
| **Swagger UI** | [http://localhost:8000/docs](http://localhost:8000/docs) |
| **ReDoc** | [http://localhost:8000/redoc](http://localhost:8000/redoc) |
| **OpenAPI JSON** | [http://localhost:8000/api/v1/openapi.json](http://localhost:8000/api/v1/openapi.json) |
| **Admin Panel** | [http://localhost:8000/admin](http://localhost:8000/admin) |
| **RabbitMQ UI** | [http://localhost:15672](http://localhost:15672) |
| **Health Check** | [http://localhost:8000/health](http://localhost:8000/health) |

### Endpoints Overview

<details>
<summary>🎫 <strong>Tickets</strong> — Public reservation flow</summary>

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/api/v1/tickets/reserve` | Reserve a seat (requires `Idempotency-Key` header) |
| `POST` | `/api/v1/tickets/confirm` | Confirm booking with payment token |
| `POST` | `/api/v1/tickets/cancel` | Cancel an active reservation |

</details>

<details>
<summary>🛡️ <strong>Admin — Events</strong> — Requires JWT Bearer token</summary>

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/api/v1/admin/events` | Create event with seat list |
| `GET` | `/api/v1/admin/events` | List all events (paginated) |
| `GET` | `/api/v1/admin/events/{id}` | Event details + seat counts |
| `GET` | `/api/v1/admin/events/{id}/stats` | Detailed seat statistics |

</details>

<details>
<summary>🔐 <strong>Admin — Auth & Locks</strong></summary>

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/api/v1/admin/login` | Get JWT access token |
| `POST` | `/api/v1/admin/locks/release` | Force-release a stuck reservation |

</details>

### Quick Example: Full Booking Flow

```bash
# 1. Create an event (admin)
TOKEN=$(curl -s -X POST http://localhost:8000/api/v1/admin/login \
  -H "Content-Type: application/json" \
  -d '{"username":"admin","password":"adminpassword"}' | jq -r .access_token)

curl -X POST http://localhost:8000/api/v1/admin/events \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"name":"Rock Concert","date":"2026-06-15T20:00:00Z","venue":"Stadium","seats":["A1","A2","A3"]}'

# 2. Reserve a seat
curl -X POST http://localhost:8000/api/v1/tickets/reserve \
  -H "Content-Type: application/json" \
  -H "Idempotency-Key: unique-key-123" \
  -d '{"ticket_id": 1}'

# 3. Confirm the booking
curl -X POST http://localhost:8000/api/v1/tickets/confirm \
  -H "Content-Type: application/json" \
  -d '{"lock_id":"<lock_id_from_step_2>","payment_token":"tok_valid"}'
```

<!-- ═══════════════════════════════════════════════════════════ -->

<a id="-environment-variables"></a>
<img src="https://capsule-render.vercel.app/api?type=soft&color=0:0d1117,50:78350f,100:a16207&height=60&section=header&text=Environment%20Variables&fontSize=22&fontColor=ffffff&fontAlignY=50&animation=fadeIn" width="100%" alt="Environment Variables"/>

> [!WARNING]
> Never commit your `.env` file. It contains secrets. The `.gitignore` already excludes it.

| Variable | Required | Default | Description |
|----------|:--------:|---------|-------------|
| `POSTGRES_SERVER` | ✅ | — | PostgreSQL host |
| `POSTGRES_USER` | ✅ | — | Database user |
| `POSTGRES_PASSWORD` | ✅ | — | Database password |
| `POSTGRES_DB` | ✅ | — | Database name |
| `DB_PORT` | | `5432` | PostgreSQL port |
| `RABBITMQ_HOST` | ✅ | — | RabbitMQ host |
| `RABBITMQ_PORT` | | `5672` | RabbitMQ AMQP port |
| `RABBITMQ_USER` | ✅ | — | RabbitMQ user |
| `RABBITMQ_PASSWORD` | ✅ | — | RabbitMQ password |
| `SECRET_KEY` | ✅ | — | JWT signing secret (change in production!) |
| `ALGORITHM` | | `HS256` | JWT algorithm |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | | `30` | JWT token lifetime (minutes) |
| `ADMIN_USERNAME` | | `admin` | Default admin username |
| `ADMIN_PASSWORD` | ✅ | — | Admin user password |
| `RESERVATION_EXPIRY_MINUTES` | | `15` | Seat hold duration before auto-release |
| `DEBUG` | | `false` | Enable debug mode & SQL echo |

<!-- ═══════════════════════════════════════════════════════════ -->

<a id="-testing"></a>
<img src="https://capsule-render.vercel.app/api?type=soft&color=0:0d1117,50:14532d,100:16a34a&height=80&section=header&text=Testing&fontSize=22&fontColor=ffffff&fontAlignY=42&desc=247%2B%20tests%20%E2%80%94%20concurrency%20battles%20included&descSize=11&descColor=bbf7d0&descAlignY=64&animation=fadeIn" width="100%" alt="Testing"/>

```bash
# Run the full suite
pytest

# With verbose output
pytest -v

# Run specific category
pytest tests/api/           # API endpoint tests
pytest tests/services/      # Business logic tests
pytest tests/repositories/  # Data access & concurrency tests
```

> [!TIP]
> All tests run with real async database sessions — no mocking the DB layer. Concurrency tests use `asyncio.gather()` to simulate real race conditions.

The test suite includes **247+ tests** covering:

- ✅ Unit tests (mocked dependencies)
- ✅ Integration tests (real async DB sessions)
- ✅ Concurrency tests (`asyncio.gather` for race condition validation)
- ✅ Security tests (lock hijacking, token expiry, timing attacks)
- ✅ Idempotency tests (duplicate request handling)

<!-- ═══════════════════════════════════════════════════════════ -->

<a id="-project-structure"></a>
<img src="https://capsule-render.vercel.app/api?type=soft&color=0:0d1117,50:312e81,100:4338ca&height=60&section=header&text=Project%20Structure&fontSize=22&fontColor=ffffff&fontAlignY=50&animation=fadeIn" width="100%" alt="Project Structure"/>

```
EventTicketingSystem/
│
├── app/
│   ├── admin/                    # SQLAdmin panel
│   │   ├── auth.py               # Session-based auth backend
│   │   ├── dashboard.py          # Custom dashboard with stats
│   │   ├── setup.py              # Admin initialization
│   │   └── views/                # ModelView definitions
│   │
│   ├── api/
│   │   ├── deps.py               # DI: repos, services, auth guard
│   │   └── v1/
│   │       ├── api.py            # Router aggregation
│   │       └── endpoints/        # Route handlers
│   │
│   ├── core/
│   │   ├── config.py             # Pydantic Settings (env-based)
│   │   ├── database.py           # Async SQLAlchemy engine + sessions
│   │   ├── exceptions.py         # Domain exception hierarchy
│   │   ├── messaging.py          # RabbitMQ publish helpers
│   │   └── security.py           # JWT + bcrypt utilities
│   │
│   ├── models/                   # SQLAlchemy ORM models
│   ├── repositories/             # Data access layer
│   ├── schemas/                  # Pydantic DTOs
│   ├── services/                 # Business logic
│   ├── workers/
│   │   └── expiry_worker.py      # RabbitMQ consumer (auto-release)
│   └── main.py                   # FastAPI app + lifespan
│
├── migrations/                   # Alembic database migrations
├── tests/                        # 247+ tests (pytest-asyncio)
├── templates/                    # Jinja2 admin templates
├── plugins/                      # RabbitMQ delayed message plugin
│
├── docker-compose.yml            # PostgreSQL + RabbitMQ + Worker
├── Dockerfile.worker             # Expiry worker container
├── pyproject.toml                # Dependencies & tooling config
└── alembic.ini                   # Migration configuration
```

<!-- ═══════════════════════════════════════════════════════════ -->

<a id="-roadmap"></a>
<img src="https://capsule-render.vercel.app/api?type=soft&color=0:5b21b6,50:7c3aed,100:0891b2&height=80&section=header&text=Roadmap&fontSize=22&fontColor=ffffff&fontAlignY=42&desc=What's%20coming%20next&descSize=11&descColor=c4b5fd&descAlignY=64&animation=fadeIn" width="100%" alt="Roadmap"/>

- [ ] 🔄 **WebSocket notifications** — Real-time seat status updates for connected clients
- [ ] 💳 **Payment gateway integration** — Stripe/PayPal for real payment processing
- [ ] 📈 **Redis caching layer** — Event stats & session caching for reduced DB load
- [ ] 🚦 **Rate limiting** — Per-IP throttling on reservation endpoints
- [ ] 🌍 **Multi-tenancy** — Isolated environments per event organizer
- [ ] 📧 **Email notifications** — Booking confirmation & expiry alerts via RabbitMQ
- [ ] 🔍 **Observability** — OpenTelemetry tracing + Prometheus metrics
- [ ] 🧪 **Load testing** — Locust/k6 benchmarks for concurrency validation
- [ ] 🖥️ **Frontend SPA** — React/Next.js seat selection interface

<!-- ═══════════════════════════════════════════════════════════ -->

<a id="-contributing"></a>
<img src="https://capsule-render.vercel.app/api?type=soft&color=0:0d1117,50:831843,100:ec4899&height=80&section=header&text=Contributing&fontSize=22&fontColor=ffffff&fontAlignY=42&desc=PRs%20welcome!&descSize=11&descColor=fbcfe8&descAlignY=64&animation=fadeIn" width="100%" alt="Contributing"/>

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

> [!NOTE]
> Code quality is enforced via pre-commit hooks. Install them with:
> ```bash
> pip install pre-commit && pre-commit install
> ```
> This runs **Black**, **isort**, and **Flake8** on every commit automatically.

<!-- ═══════════════════════════════════════════════════════════ -->

<img src="https://capsule-render.vercel.app/api?type=waving&color=0:0d1117,50:1a1b4b,100:0891b2&height=120&section=footer&text=No%20seat%20should%20ever%20be%20sold%20twice.&fontSize=14&fontColor=67e8f9&fontAlignY=55&desc=Made%20with%20%E2%9D%A4%EF%B8%8F%20and%20SELECT%20...%20FOR%20UPDATE%20NOWAIT&descSize=10&descColor=94a3b8&descAlignY=72&animation=twinkling" width="100%" alt="Footer"/>
