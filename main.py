from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime
import os
from dotenv import load_dotenv

from yfinance_service import YFinanceService
from supabase_service import SupabaseService

load_dotenv()

app = FastAPI(title="PIMP API", version="1.0.0")

# CORS middleware for Next.js frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "https://your-frontend-url.com"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize services
yf_service = YFinanceService()
db_service = SupabaseService()

# Pydantic models
class TransactionCreate(BaseModel):
    portfolio_id: str
    ticker: str
    transaction_type: str
    quantity: float
    price: float
    currency: str = 'USD'
    fees: float = 0
    transaction_date: str
    notes: Optional[str] = None

class PortfolioCreate(BaseModel):
    name: str
    currency: str = 'USD'

# Routes
@app.get("/")
def read_root():
    """
    Health check endpoint.
    
    Parameters:
        None
    
    Returns:
        dict: A message indicating the API is running.
    """
    return {"message": "PIMP API is running"}

@app.post("/portfolios")
def create_portfolio(portfolio: PortfolioCreate):
    """
    Create a new portfolio.
    
    Parameters:
        Request Body (JSON):
            - name (str, required): The name of the portfolio.
            - currency (str, optional): The currency for the portfolio. Defaults to 'MYR'.
    
    Returns:
        dict: The created portfolio object.
    """
    try:
        result = db_service.create_portfolio(portfolio.name, portfolio.currency)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/portfolios")
def get_portfolios():
    """
    Get all portfolios.
    
    Parameters:
        None
    
    Returns:
        list: A list of all portfolio objects.
    """
    try:
        portfolios = db_service.get_portfolios()
        return portfolios
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/transactions")
def add_transaction(transaction: TransactionCreate):
    """
    Add a new transaction.
    
    Parameters:
        Request Body (JSON):
            - portfolio_id (str, required): The ID of the portfolio.
            - ticker (str, required): The stock ticker symbol.
            - transaction_type (str, required): Type of transaction (e.g., 'buy', 'sell').
            - quantity (float, required): Number of shares.
            - price (float, required): Price per share.
            - currency (str, optional): Currency of the transaction (e.g., 'USD', 'MYR'). Defaults to 'USD'.
            - fees (float, optional): Transaction fees. Defaults to 0.
            - transaction_date (str, required): Date of the transaction.
            - notes (str, optional): Additional notes for the transaction.
    
    Returns:
        dict: The created transaction object.
    """
    try:
        result = db_service.add_transaction(transaction.model_dump())
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/portfolios/{portfolio_id}/transactions")
def get_transactions(portfolio_id: str):
    """
    Get all transactions for a portfolio.
    
    Parameters:
        Path Parameters:
            - portfolio_id (str, required): The unique identifier of the portfolio.
    
    Returns:
        list: A list of all transaction objects for the specified portfolio.
    """
    try:
        transactions = db_service.get_transactions(portfolio_id)
        return transactions
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.delete("/portfolios/{portfolio_id}/transactions")
def delete_all_transactions(portfolio_id: str):
    """
    Delete all transactions and holdings for a portfolio.
    
    Parameters:
        Path Parameters:
            - portfolio_id (str, required): The unique identifier of the portfolio.
    
    Returns:
        dict: A message confirming deletion.
    """
    try:
        db_service.delete_all_transactions(portfolio_id)
        return {"message": "All transactions and holdings deleted successfully"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/portfolios/{portfolio_id}/holdings")
def get_holdings(portfolio_id: str):
    """
    Get current holdings with live prices, converted to portfolio currency.
    
    Parameters:
        Path Parameters:
            - portfolio_id (str, required): The unique identifier of the portfolio.
    
    Returns:
        list: A list of holding objects enriched with current_price, current_value,
              unrealized_gain, unrealized_gain_pct, and currency conversion info.
    """
    try:
        # Get portfolio to determine target currency
        portfolio = db_service.get_portfolio(portfolio_id)
        if not portfolio:
            raise HTTPException(status_code=404, detail="Portfolio not found")
        
        portfolio_currency = portfolio.get('currency', 'USD')
        holdings = db_service.get_holdings(portfolio_id)
        
        # Get current prices for all tickers
        tickers = [h['ticker'] for h in holdings]
        if tickers:
            current_prices = yf_service.get_multiple_prices(tickers)
            
            # Get stock currencies and collect unique currencies for FX conversion
            stock_currencies = {}
            for ticker in tickers:
                try:
                    info = yf_service.get_stock_info(ticker)
                    stock_currencies[ticker] = info.get('currency', 'USD')
                except:
                    stock_currencies[ticker] = 'USD'  # Default to USD if lookup fails
            
            # Get exchange rates for all unique currencies
            unique_currencies = set(stock_currencies.values())
            fx_rates = yf_service.get_multiple_exchange_rates(list(unique_currencies), portfolio_currency)
            
            # Enrich holdings with current prices and calculations (in portfolio currency)
            for holding in holdings:
                ticker = holding['ticker']
                current_price = current_prices.get(ticker)
                stock_currency = stock_currencies.get(ticker, 'USD')
                fx_rate = fx_rates.get(stock_currency, 1.0) or 1.0
                
                if current_price:
                    # Convert price to portfolio currency
                    converted_price = current_price * fx_rate
                    
                    holding['original_currency'] = stock_currency
                    holding['current_price_original'] = current_price
                    holding['current_price'] = converted_price
                    holding['fx_rate'] = fx_rate
                    holding['portfolio_currency'] = portfolio_currency
                    
                    # Calculate values in portfolio currency
                    # Note: avg_cost_basis should already be stored in its original transaction currency
                    # For accurate calculation, we'd need the transaction currency too
                    holding['current_value'] = holding['total_quantity'] * converted_price
                    
                    # Convert cost basis to portfolio currency for gain calculation
                    # Assuming avg_cost_basis is in the stock's native currency
                    converted_cost_basis = holding['avg_cost_basis'] * fx_rate
                    holding['avg_cost_basis_converted'] = converted_cost_basis
                    
                    holding['unrealized_gain'] = (converted_price - converted_cost_basis) * holding['total_quantity']
                    holding['unrealized_gain_pct'] = ((converted_price / converted_cost_basis) - 1) * 100 if converted_cost_basis > 0 else 0
                    
        return holdings
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/portfolios/{portfolio_id}/summary")
def get_portfolio_summary(
    portfolio_id: str,
    benchmark: str = "SPY",
    period: str = "1y"
):
    """
    Get portfolio summary with key metrics including alpha, beta, Sharpe ratio, and more.
    
    Parameters:
        Path Parameters:
            - portfolio_id (str, required): The unique identifier of the portfolio.
        Query Parameters:
            - benchmark (str, optional): Benchmark ticker symbol. Defaults to 'SPY' (S&P 500).
            - period (str, optional): Time period for calculations. Options: '1m', '3m', '6m', '1y', '2y', '5y'. Defaults to '1y'.
    
    Returns:
        dict: Portfolio summary containing:
            - total_value: Total portfolio value in portfolio currency
            - total_cost: Total cost basis
            - total_unrealized_gain: Total unrealized gain/loss
            - total_unrealized_gain_pct: Unrealized gain as percentage
            - holdings_count: Number of holdings
            - alpha: Jensen's Alpha (excess return vs CAPM, as %)
            - beta: Portfolio beta (volatility relative to benchmark)
            - sharpe_ratio: Risk-adjusted return measure
            - treynor_ratio: Excess return per unit of systematic risk
            - information_ratio: Risk-adjusted excess return vs benchmark
            - volatility: Annualized portfolio volatility (as %)
            - total_return: Total return over period (as %)
            - benchmark_return: Benchmark return over period (as %)
            - correlation: Correlation with benchmark
            - max_drawdown: Maximum drawdown over period (as %)
    """
    try:
        # Get portfolio
        portfolio = db_service.get_portfolio(portfolio_id)
        if not portfolio:
            raise HTTPException(status_code=404, detail="Portfolio not found")
        
        portfolio_currency = portfolio.get('currency', 'USD')
        
        # Get holdings with current prices
        holdings = db_service.get_holdings(portfolio_id)
        
        if not holdings:
            return {
                "portfolio_id": portfolio_id,
                "portfolio_name": portfolio.get('name'),
                "portfolio_currency": portfolio_currency,
                "total_value": 0,
                "total_cost": 0,
                "total_unrealized_gain": 0,
                "total_unrealized_gain_pct": 0,
                "holdings_count": 0,
                "metrics": {"error": "No holdings in portfolio"}
            }
        
        # Get current prices for all tickers
        tickers = [h['ticker'] for h in holdings]
        current_prices = yf_service.get_multiple_prices(tickers)
        
        # Get stock currencies and FX rates
        stock_currencies = {}
        for ticker in tickers:
            try:
                info = yf_service.get_stock_info(ticker)
                stock_currencies[ticker] = info.get('currency', 'USD')
            except:
                stock_currencies[ticker] = 'USD'
        
        unique_currencies = set(stock_currencies.values())
        fx_rates = yf_service.get_multiple_exchange_rates(list(unique_currencies), portfolio_currency)
        
        # Enrich holdings with current values
        total_value = 0
        total_cost = 0
        
        for holding in holdings:
            ticker = holding['ticker']
            current_price = current_prices.get(ticker)
            stock_currency = stock_currencies.get(ticker, 'USD')
            fx_rate = fx_rates.get(stock_currency, 1.0) or 1.0
            
            if current_price:
                converted_price = current_price * fx_rate
                holding['current_value'] = holding['total_quantity'] * converted_price
                holding['current_price'] = converted_price
                total_value += holding['current_value']
                
                # Cost basis conversion
                converted_cost = holding['avg_cost_basis'] * fx_rate * holding['total_quantity']
                total_cost += converted_cost
        
        # Calculate unrealized gain
        total_unrealized_gain = total_value - total_cost
        total_unrealized_gain_pct = ((total_value / total_cost) - 1) * 100 if total_cost > 0 else 0
        
        # Calculate portfolio metrics (alpha, beta, etc.)
        metrics = yf_service.calculate_portfolio_metrics(
            holdings=holdings,
            benchmark_ticker=benchmark,
            period=period
        )
        
        return {
            "portfolio_id": portfolio_id,
            "portfolio_name": portfolio.get('name'),
            "portfolio_currency": portfolio_currency,
            "total_value": round(total_value, 2),
            "total_cost": round(total_cost, 2),
            "total_unrealized_gain": round(total_unrealized_gain, 2),
            "total_unrealized_gain_pct": round(total_unrealized_gain_pct, 2),
            "holdings_count": len(holdings),
            "metrics": metrics
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/market/price/{ticker}")
def get_current_price(ticker: str):
    """
    Get current price for a ticker.
    
    Parameters:
        Path Parameters:
            - ticker (str, required): The stock ticker symbol (e.g., 'AAPL', 'GOOGL').
    
    Returns:
        dict: Price data for the specified ticker.
    """
    try:
        price_data = yf_service.get_current_price(ticker)
        return price_data
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/market/info/{ticker}")
def get_stock_info(ticker: str):
    """
    Get detailed stock information.
    
    Parameters:
        Path Parameters:
            - ticker (str, required): The stock ticker symbol (e.g., 'AAPL', 'GOOGL').
    
    Returns:
        dict: Detailed information about the specified stock.
    """
    try:
        info = yf_service.get_stock_info(ticker)
        return info
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("PORT", 8000))
    uvicorn.run(app, host="0.0.0.0", port=port)