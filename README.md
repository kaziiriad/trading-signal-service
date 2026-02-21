# Trading Signal Service

A backend service that receives trading signals via webhooks and executes them through a broker API.

## Overview

I built this service to handle trading signal processing in real-time. When a signal comes in through a webhook, the service:

1. Parses and validates the signal
2. Executes the trade via a mock broker
3. Tracks the order lifecycle (pending → executed → closed)
4. Broadcasts updates via WebSocket
5. Logs all activity for audit trails

## Architecture

```mermaid
flowchart TD

  User[User/Trading Platform]
  Webhook[Webhook POST /webhook/receive-signal]
  FastAPI[FastAPI Web Server]

  subgraph Signal Processing
      Parser[Signal Parser]
      Validator[Signal Validator]
      Queue[Celery Task Queue]
  end

  subgraph Background Worker
      Worker[Celery Worker]
      Broker[Mock Broker]
  end

  subgraph Data Layer
      PG[(PostgreSQL<br/>Orders & Accounts)]
      Mongo[(MongoDB<br/>Activity Logs)]
  end

  subgraph Real-time Layer
      Redis[(Redis Pub/Sub)]
      SocketIO[Socket.IO Server]
  end

  Dashboard[Web Dashboard]
  Browser[Browser Client]

  User -->|Signal| Webhook
  Webhook -->|200 OK| FastAPI
  FastAPI --> Parser
  Parser --> Validator
  Validator --> Queue
  Queue --> Worker
  Worker --> Broker
  Worker --> PG
  Worker --> Mongo

  Worker -->|Publish Events| Redis
  Redis -->|Subscribe| SocketIO
  SocketIO -->|WebSocket| Browser
  SocketIO -->|SSE| Dashboard

  PG -.->|Analytics API| FastAPI
  FastAPI -.->|Stats Data| Dashboard

  style User fill:#e1f5ff
  style Browser fill:#fff4e6
  style PG fill:#e8f5e9
  style Mongo fill:#fff3e0
  style Redis fill:#fce4ec
```

### Data Flow Summary

1. **Signal Ingestion**: Webhook → FastAPI → Parser → Validator → Celery Queue
2. **Order Processing**: Worker → Mock Broker → Database (PostgreSQL + MongoDB)
3. **Broadcast**: Worker → Redis (publish) → Web Server (subscribe) → Socket.IO → Browser
4. **Analytics**: Dashboard → API → PostgreSQL → Calculate Stats

## Tech Stack

- **Backend**: FastAPI (Python 3.13)
- **Task Queue**: Celery with Redis
- **Databases**: PostgreSQL (orders/accounts), MongoDB (activity logs)
- **Real-time**: Socket.IO with Redis pub/sub
- **Containerization**: Docker Compose

## Project Structure

```
trading-signal-service/
├── app/
│   ├── api/              # API endpoints (webhooks, orders, accounts, analytics)
│   ├── core/             # Signal parser, validator, mock broker
│   ├── db/               # SQLAlchemy models, repository layer
│   ├── models/           # Pydantic domain models
│   └── services/         # Socket.IO, analytics service
├── worker/                # Celery background tasks
├── static/                # Dashboard and WebSocket listener pages
└── docker-compose.yml     # Container orchestration
```

## Quick Start

### Prerequisites

- Docker and Docker Compose
- Ports `8080`, `5433`, `27018`, `6380` available

### Running the Service

```bash
# Clone and start
git clone https://github.com/kaziiriad/trading-signal-service.git
cd trading-signal-service
docker compose up --build
```

The service will be available at:
- **API**: http://localhost:8080
- **Signal Listener**: http://localhost:8080/listener
- **Dashboard**: http://localhost:8080/dashboard
- **Health Check**: http://localhost:8080/health

## Signal Format

Webhook expects JSON:

```json
{
  "message": "BUY EURUSD @1.0850\n\nSL 1.0840\nTP 1.0890"
}
```

Headers: `X-User-ID: {your_user_id}`

## API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/health` | GET | Health check |
| `/webhook/receive-signal` | POST | Receive trading signals |
| `/orders` | GET | Get user's orders |
| `/orders/{id}` | GET | Get order details |
| `/accounts` | POST | Link broker account |
| `/analytics/stats?user_id={id}` | GET | Performance statistics |


## Testing

### Signal Parsing & Validation

I tested the signal parser and validator extensively to ensure robustness:

```bash
# Test webhook with valid BUY signal
curl -X POST http://localhost:8080/webhook/receive-signal \
  -H "Content-Type: application/json" \
  -H "X-User-ID: test_user_001" \
  -d '{"message": "BUY EURUSD @1.0850\n\nSL 1.0840\nTP 1.0890"}'

# Test with optional entry price omitted (uses market price)
curl -X POST http://localhost:8080/webhook/receive-signal \
  -H "Content-Type: application/json" \
  -d '{"message": "SELL GBPUSD\n\nSL 1.2680\nTP 1.2600"}'

# Test invalid action (should return 400)
curl -X POST http://localhost:8080/webhook/receive-signal \
  -H "Content-Type: application/json" \
  -d '{"message": "HOLD EURUSD\n\nSL 1.0840\nTP 1.0890"}'

# Test invalid SL/TP relationship for BUY (SL > TP, should fail)
curl -X POST http://localhost:8080/webhook/receive-signal \
  -H "Content-Type: application/json" \
  -d '{"message": "BUY EURUSD\n\nSL 1.0890\nTP 1.0840"}'
```

### WebSocket Connection Testing

The `/listener` page at `http://localhost:8080/listener` provides a live WebSocket monitor:

- Shows connection status and session ID
- Displays all order events in real-time
- Color-codes events by status (pending, executed, closed, failed)
- Shows full order details for each event

### Analytics Testing

```bash
# Check performance stats after sending some signals
curl "http://localhost:8080/analytics/stats?user_id=test_user_001"
```

Expected response includes:
- `total_trades`: Total closed orders
- `win_rate`: Percentage of winning trades
- `win_loss_ratio`: Ratio of wins to losses
- `profit_factor`: Total profit divided by total loss
- `net_profit`: Overall profit/loss

## Architecture Decisions

### Why Socket.IO + Redis pub/sub?

I initially tried RedisManager with Socket.IO, but it was blocking WebSocket connections in my setup. I implemented a custom Redis pub/sub solution where:

- Worker publishes order events to Redis
- Web server subscribes and emits to Socket.IO clients
- This keeps worker and web server decoupled

### Why 60/35/5 win rate simulation?

I chose this distribution to make the simulation realistic while still showing varied outcomes. It produces enough wins to demonstrate profit factor calculations.
