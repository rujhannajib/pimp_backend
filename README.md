# PIMP Backend

**Personal Investment Management Platform** - A FastAPI backend for tracking investment portfolios with real-time market data.

## Features

- **Portfolio Management** - Create and manage multiple investment portfolios
- **Transaction Tracking** - Record buy/sell transactions with fees and notes
- **Live Market Data** - Real-time stock prices via yfinance
- **Multi-Currency Support** - Automatic FX conversion to portfolio currency
- **Portfolio Analytics** - Alpha, Beta, Sharpe ratio, max drawdown, and more
- **Supabase Integration** - Persistent storage with auto-updating holdings view

## Tech Stack

- **FastAPI** - Modern Python web framework
- **Supabase** - PostgreSQL database backend
- **yfinance** - Yahoo Finance market data
- **Pydantic** - Data validation
- **uvicorn** - ASGI server

## Installation

```bash
# Clone the repository
git clone <repo-url>
cd pimp_backend

# Create virtual environment and install dependencies
python -m venv .venv
source .venv/bin/activate  # Linux/macOS
pip install -e .
```

## Configuration

Create a `.env` file in the project root:

```env
SUPABASE_URL=your_supabase_project_url
SUPABASE_KEY=your_supabase_anon_key
PORT=8000  # optional, defaults to 8000
```

## Running the Server

```bash
# Development
uvicorn main:app --reload

# Production
python main.py
```

The API will be available at `http://localhost:8000`.

## API Endpoints

### Health Check
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/` | API health check |

### Portfolios
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/portfolios` | Create a new portfolio |
| GET | `/portfolios` | List all portfolios |
| GET | `/portfolios/{portfolio_id}/holdings` | Get holdings with live prices |
| GET | `/portfolios/{portfolio_id}/summary` | Get portfolio metrics (alpha, beta, Sharpe, etc.) |

### Transactions
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/transactions` | Add a transaction |
| GET | `/portfolios/{portfolio_id}/transactions` | List portfolio transactions |
| DELETE | `/portfolios/{portfolio_id}/transactions` | Delete all portfolio transactions |

### Market Data
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/market/price/{ticker}` | Get current price for a ticker |
| GET | `/market/info/{ticker}` | Get detailed stock information |

## Example Usage

### Create a Portfolio
```bash
curl -X POST http://localhost:8000/portfolios \
  -H "Content-Type: application/json" \
  -d '{"name": "Growth Portfolio", "currency": "USD"}'
```

### Add a Transaction
```bash
curl -X POST http://localhost:8000/transactions \
  -H "Content-Type: application/json" \
  -d '{
    "portfolio_id": "your-portfolio-id",
    "ticker": "AAPL",
    "transaction_type": "buy",
    "quantity": 10,
    "price": 150.00,
    "currency": "USD",
    "fees": 5.00,
    "transaction_date": "2024-01-15"
  }'
```

### Get Portfolio Summary with Metrics
```bash
curl "http://localhost:8000/portfolios/{portfolio_id}/summary?benchmark=SPY&period=1y"
```

## API Documentation

Interactive API docs available at:
- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

## License

MIT
