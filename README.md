# P2P Chat System

A peer-to-peer chat application built for a computer networks course. Peers register with a central STUN-like discovery server over HTTP, then communicate directly over TCP.

## Features

- **STUN discovery server** — Flask-based HTTP API for peer registration and lookup
- **Direct P2P messaging** — TCP connections between peers after discovery
- **Call flow** — Incoming call requests with accept/reject handling
- **Real-time chat** — Bidirectional messaging with disconnect notifications
- **Docker support** — Containerized STUN server and peer clients
- **Automated tests** — Integration tests for all STUN server endpoints

## Architecture

```
┌─────────────┐         HTTP          ┌─────────────┐
│   Peer A    │────── Register ──────>│ STUN Server │
│             │<───── Peer List ──────│             │
└─────────────┘                       └─────────────┘
      │                                       ▲
      │         TCP Direct Connection         │
      └──────────────────┐                    │
                         v                    │
                  ┌─────────────┐    HTTP     │
                  │   Peer B    │─────────────┘
                  └─────────────┘
```

### Components

| Component | Protocol | Responsibility |
|-----------|----------|----------------|
| STUN Server | HTTP (Flask) | Peer registration, discovery, and health checks |
| Peer Client | TCP + HTTP | Acts as both TCP server and client for P2P chat |

## Project Structure

```
p2p-chat-system/
├── stun_server/
│   └── app.py                  # STUN discovery server
├── peer/
│   └── client.py               # P2P chat peer client
├── tests/
│   └── test_stun_server.py     # STUN server integration tests
├── docker/
│   ├── stun.Dockerfile         # STUN server image
│   └── peer.Dockerfile         # Peer client image
├── docs/
│   ├── project-report-fa.md    # Full technical report (Persian)
│   ├── quickstart-fa.md        # Quick start guide (Persian)
│   └── summary-fa.md           # Project summary (Persian)
├── docker-compose.yml
├── requirements.txt
└── README.md
```

## Requirements

- Python 3.9+
- pip

## Installation

```bash
git clone https://github.com/<your-username>/p2p-chat-system.git
cd p2p-chat-system
pip install -r requirements.txt
```

## Quick Start

### 1. Start the STUN server

```bash
cd stun_server
python app.py
```

The server listens on `http://localhost:8000`.

### 2. Run tests (optional)

In a separate terminal:

```bash
python tests/test_stun_server.py
```

### 3. Start peer clients

**Terminal 2 — Alice:**

```bash
cd peer
python client.py alice http://localhost:8000 5001
```

**Terminal 3 — Bob:**

```bash
cd peer
python client.py bob http://localhost:8000 5002
```

### 4. Chat between peers

1. Select `1` to list online peers
2. Select `2` to call a peer and enter their username
3. The callee selects `3` to answer the incoming call
4. Type messages and press Enter; type `quit` to end the chat

## STUN Server API

| Method | Endpoint | Description | Status Codes |
|--------|----------|-------------|--------------|
| `POST` | `/register` | Register or update a peer | 200, 201, 400, 500 |
| `GET` | `/peers` | List all registered peers | 200, 500 |
| `GET` | `/peerinfo?username=<name>` | Get peer details | 200, 400, 404, 500 |
| `POST` | `/unregister` | Remove a peer | 200, 400, 404, 500 |
| `GET` | `/health` | Server health check | 200 |

### Example requests

```bash
# Register a peer
curl -X POST http://localhost:8000/register \
  -H "Content-Type: application/json" \
  -d '{"username":"alice","ip":"127.0.0.1","port":5001}'

# List peers
curl http://localhost:8000/peers

# Get peer info
curl "http://localhost:8000/peerinfo?username=alice"

# Health check
curl http://localhost:8000/health
```

## TCP Message Format

Messages exchanged between peers use JSON:

```json
{
  "type": "message | call_request | call_response | disconnect",
  "username": "sender_username",
  "content": "message content",
  "timestamp": 1234567890.123
}
```

## Docker

### Start the STUN server only

```bash
docker compose up stun-server
```

### Start STUN server with example peers

```bash
docker compose --profile peers up
```

### Run a custom peer

```bash
docker compose run --rm \
  -e USERNAME=charlie \
  -e TCP_PORT=5003 \
  -p 5003:5003 \
  peer-alice
```

## Limitations

- Each peer can chat with only one other peer at a time
- Peer data is stored in memory and lost on server restart
- NAT traversal is not supported in this version
- File transfer and GUI are not implemented

## Documentation

Additional documentation in Persian is available in the `docs/` directory:

- [Quick Start (FA)](docs/quickstart-fa.md)
- [Project Summary (FA)](docs/summary-fa.md)
- [Technical Report (FA)](docs/project-report-fa.md)

## License

This project is for educational purposes.

## Author

Computer Networks course project — Amirkabir University of Technology (Tehran Polytechnic)
