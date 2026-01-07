# Event Ticketing System

## Overview
High-performance event ticketing system backend built with FastAPI, PostgreSQL (Async), and RabbitMQ.

## Quick Start

### Prerequisites
- Docker & Docker Compose
- Python 3.14+

### Setup
1. **Clone the repository**
2. **Environment Setup**
   ```bash
   cp .env.example .env
   ```
3. **Start Infrastructure**
   ```bash
   docker-compose up -d
   ```
4. **Install Dependencies (Local Dev)**
   ```bash
   pip install -e .[dev]
   ```

### Testing
Run the test suite:
```bash
pytest
```

## Architecture
- **API:** FastAPI (Async)
- **Database:** PostgreSQL 16 (via SQLAlchemy Async)
- **Messaging:** RabbitMQ with Delayed Message Plugin
