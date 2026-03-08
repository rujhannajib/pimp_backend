import yfinance as yf
from datetime import datetime, timedelta
from typing import Dict, List, Optional
import pandas as pd
import numpy as np

class YFinanceService:
    @staticmethod
    def get_current_price(ticker: str) -> Dict:
        """Get current price for a ticker"""
        try:
            stock = yf.Ticker(ticker)
            info = stock.info
            
            return {
                "ticker": ticker,
                "price": info.get('currentPrice') or info.get('regularMarketPrice'),
                "currency": info.get('currency', 'MYR'),
                "name": info.get('longName', ticker),
                "timestamp": datetime.now().isoformat()
            }
        except Exception as e:
            raise Exception(f"Error fetching price for {ticker}: {str(e)}")
    
    @staticmethod
    def get_multiple_prices(tickers: List[str]) -> Dict:
        """Get current prices for multiple tickers efficiently"""
        try:
            data = yf.download(tickers, period='1d', progress=False)
            results = {}
            
            for ticker in tickers:
                try:
                    price = data['Close'][ticker].iloc[-1] if len(tickers) > 1 else data['Close'].iloc[-1]
                    results[ticker] = float(price)
                except:
                    results[ticker] = None
                    
            return results
        except Exception as e:
            raise Exception(f"Error fetching multiple prices: {str(e)}")
    
    @staticmethod
    def get_historical_data(ticker: str, start_date: str, end_date: str = None) -> pd.DataFrame:
        """Get historical price data"""
        try:
            if end_date is None:
                end_date = datetime.now().strftime('%Y-%m-%d')
                
            stock = yf.Ticker(ticker)
            hist = stock.history(start=start_date, end=end_date)
            
            return hist
        except Exception as e:
            raise Exception(f"Error fetching historical data for {ticker}: {str(e)}")
    
    @staticmethod
    def get_stock_info(ticker: str) -> Dict:
        """Get detailed stock information"""
        try:
            stock = yf.Ticker(ticker)
            info = stock.info
            
            return {
                "ticker": ticker,
                "name": info.get('longName', ticker),
                "sector": info.get('sector'),
                "industry": info.get('industry'),
                "currency": info.get('currency', 'MYR'),
                "exchange": info.get('exchange'),
                "market_cap": info.get('marketCap'),
                "pe_ratio": info.get('trailingPE'),
                "dividend_yield": info.get('dividendYield')
            }
        except Exception as e:
            raise Exception(f"Error fetching stock info for {ticker}: {str(e)}")
    
    @staticmethod
    def get_exchange_rate(from_currency: str, to_currency: str) -> float:
        """
        Get current exchange rate between two currencies.
        
        Parameters:
            from_currency (str): Source currency code (e.g., 'USD').
            to_currency (str): Target currency code (e.g., 'MYR').
        
        Returns:
            float: The exchange rate (1 from_currency = X to_currency).
        """
        if from_currency == to_currency:
            return 1.0
        
        try:
            # yfinance uses format like "USDMYR=X" for currency pairs
            pair = f"{from_currency}{to_currency}=X"
            ticker = yf.Ticker(pair)
            data = ticker.history(period='1d')
            
            if data.empty:
                raise Exception(f"No data found for currency pair {from_currency}/{to_currency}")
            
            return float(data['Close'].iloc[-1])
        except Exception as e:
            raise Exception(f"Error fetching exchange rate {from_currency}/{to_currency}: {str(e)}")
    
    @staticmethod
    def get_multiple_exchange_rates(from_currencies: List[str], to_currency: str) -> Dict[str, float]:
        """
        Get exchange rates for multiple currencies to a single target currency.
        
        Parameters:
            from_currencies (List[str]): List of source currency codes.
            to_currency (str): Target currency code.
        
        Returns:
            Dict[str, float]: Mapping of source currencies to their exchange rates.
        """
        rates = {}
        unique_currencies = set(from_currencies)
        
        for from_currency in unique_currencies:
            if from_currency == to_currency:
                rates[from_currency] = 1.0
            else:
                try:
                    pair = f"{from_currency}{to_currency}=X"
                    ticker = yf.Ticker(pair)
                    data = ticker.history(period='1d')
                    
                    if not data.empty:
                        rates[from_currency] = float(data['Close'].iloc[-1])
                    else:
                        rates[from_currency] = None
                except:
                    rates[from_currency] = None
        
        return rates

    @staticmethod
    def calculate_portfolio_metrics(
        holdings: List[Dict],
        benchmark_ticker: str = "SPY",
        period: str = "1y",
        risk_free_rate: float = 0.05
    ) -> Dict:
        """
        Calculate portfolio metrics including alpha, beta, Sharpe ratio, and more.
        
        Parameters:
            holdings: List of holdings with 'ticker', 'total_quantity', and 'current_value'
            benchmark_ticker: Benchmark ticker symbol (default: SPY for S&P 500)
            period: Time period for calculations (default: 1y)
            risk_free_rate: Annual risk-free rate (default: 5%)
        
        Returns:
            Dict with portfolio metrics
        """
        if not holdings:
            return {
                "alpha": None,
                "beta": None,
                "sharpe_ratio": None,
                "volatility": None,
                "total_return": None,
                "benchmark_return": None,
                "correlation": None,
                "treynor_ratio": None,
                "information_ratio": None,
                "max_drawdown": None,
                "error": "No holdings in portfolio"
            }

        try:
            # Calculate portfolio weights
            total_value = sum(h.get('current_value', 0) or 0 for h in holdings)
            if total_value == 0:
                return {"error": "Portfolio has no value"}
            
            tickers = [h['ticker'] for h in holdings]
            weights = {h['ticker']: (h.get('current_value', 0) or 0) / total_value for h in holdings}
            
            # Download historical data for all tickers + benchmark
            all_tickers = tickers + [benchmark_ticker]
            end_date = datetime.now()
            
            # Determine start date based on period
            period_mapping = {
                "1m": 30,
                "3m": 90,
                "6m": 180,
                "1y": 365,
                "2y": 730,
                "5y": 1825
            }
            days = period_mapping.get(period, 365)
            start_date = end_date - timedelta(days=days)
            
            # Download data
            data = yf.download(
                all_tickers,
                start=start_date.strftime('%Y-%m-%d'),
                end=end_date.strftime('%Y-%m-%d'),
                progress=False
            )
            
            if data.empty:
                return {"error": "Could not fetch historical data"}
            
            # Get closing prices
            if len(all_tickers) > 1:
                close_prices = data['Close']
            else:
                close_prices = data[['Close']].rename(columns={'Close': all_tickers[0]})
            
            # Calculate daily returns
            returns = close_prices.pct_change().dropna()
            
            if returns.empty or len(returns) < 20:
                return {"error": "Insufficient historical data for calculations"}
            
            # Calculate portfolio daily returns (weighted sum)
            portfolio_returns = pd.Series(0.0, index=returns.index)
            for ticker in tickers:
                if ticker in returns.columns:
                    portfolio_returns += weights[ticker] * returns[ticker].fillna(0)
            
            # Get benchmark returns
            if benchmark_ticker not in returns.columns:
                return {"error": f"Could not fetch benchmark data for {benchmark_ticker}"}
            
            benchmark_returns = returns[benchmark_ticker]
            
            # Align portfolio and benchmark returns
            aligned = pd.DataFrame({
                'portfolio': portfolio_returns,
                'benchmark': benchmark_returns
            }).dropna()
            
            if len(aligned) < 20:
                return {"error": "Insufficient aligned data for calculations"}
            
            portfolio_returns = aligned['portfolio']
            benchmark_returns = aligned['benchmark']
            
            # Calculate Beta
            covariance = portfolio_returns.cov(benchmark_returns)
            benchmark_variance = benchmark_returns.var()
            beta = covariance / benchmark_variance if benchmark_variance != 0 else 0
            
            # Annualized returns (252 trading days)
            trading_days = 252
            portfolio_annual_return = portfolio_returns.mean() * trading_days
            benchmark_annual_return = benchmark_returns.mean() * trading_days
            
            # Calculate Alpha (CAPM)
            alpha = portfolio_annual_return - (risk_free_rate + beta * (benchmark_annual_return - risk_free_rate))
            
            # Volatility (annualized standard deviation)
            volatility = portfolio_returns.std() * np.sqrt(trading_days)
            benchmark_volatility = benchmark_returns.std() * np.sqrt(trading_days)
            
            # Sharpe Ratio
            sharpe_ratio = (portfolio_annual_return - risk_free_rate) / volatility if volatility != 0 else 0
            
            # Treynor Ratio
            treynor_ratio = (portfolio_annual_return - risk_free_rate) / beta if beta != 0 else 0
            
            # Information Ratio
            active_returns = portfolio_returns - benchmark_returns
            tracking_error = active_returns.std() * np.sqrt(trading_days)
            information_ratio = (portfolio_annual_return - benchmark_annual_return) / tracking_error if tracking_error != 0 else 0
            
            # Correlation with benchmark
            correlation = portfolio_returns.corr(benchmark_returns)
            
            # Maximum Drawdown
            cumulative_returns = (1 + portfolio_returns).cumprod()
            rolling_max = cumulative_returns.expanding().max()
            drawdowns = (cumulative_returns - rolling_max) / rolling_max
            max_drawdown = drawdowns.min()
            
            # Total return over period
            total_return = (1 + portfolio_returns).prod() - 1
            benchmark_total_return = (1 + benchmark_returns).prod() - 1
            
            # R-squared
            r_squared = correlation ** 2
            
            return {
                "alpha": round(float(alpha) * 100, 2),  # As percentage
                "beta": round(float(beta), 3),
                "sharpe_ratio": round(float(sharpe_ratio), 3),
                "treynor_ratio": round(float(treynor_ratio), 3),
                "information_ratio": round(float(information_ratio), 3),
                "volatility": round(float(volatility) * 100, 2),  # As percentage
                "total_return": round(float(total_return) * 100, 2),  # As percentage
                "annualized_return": round(float(portfolio_annual_return) * 100, 2),  # As percentage
                "benchmark_return": round(float(benchmark_total_return) * 100, 2),  # As percentage
                "benchmark_annualized_return": round(float(benchmark_annual_return) * 100, 2),  # As percentage
                "correlation": round(float(correlation), 3),
                "r_squared": round(float(r_squared), 3),
                "max_drawdown": round(float(max_drawdown) * 100, 2),  # As percentage
                "benchmark_volatility": round(float(benchmark_volatility) * 100, 2),  # As percentage
                "benchmark_ticker": benchmark_ticker,
                "period": period,
                "risk_free_rate": round(risk_free_rate * 100, 2),  # As percentage
                "data_points": len(aligned)
            }
            
        except Exception as e:
            return {"error": f"Error calculating metrics: {str(e)}"}