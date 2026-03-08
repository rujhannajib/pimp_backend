from supabase import create_client, Client
from typing import Dict, List, Optional
from datetime import datetime
import os

class SupabaseService:
    def __init__(self):
        url = os.getenv("SUPABASE_URL")
        key = os.getenv("SUPABASE_KEY")
        self.client: Client = create_client(url, key)
    
    # Portfolio operations
    def create_portfolio(self, name: str, currency: str = 'USD') -> Dict:
        """Create a new portfolio"""
        data = {
            "name": name,
            "currency": currency
        }
        response = self.client.table('portfolios').insert(data).execute()
        return response.data[0]
    
    def get_portfolios(self) -> List[Dict]:
        """Get all portfolios"""
        response = self.client.table('portfolios').select("*").execute()
        return response.data
    
    def get_portfolio(self, portfolio_id: str) -> Optional[Dict]:
        """Get a single portfolio by ID"""
        response = self.client.table('portfolios')\
            .select("*")\
            .eq('id', portfolio_id)\
            .execute()
        return response.data[0] if response.data else None
    
    # Transaction operations
    def add_transaction(self, transaction_data: Dict) -> Dict:
        """Add a new transaction (holdings view auto-updates from transactions)"""
        # Normalize transaction_type to uppercase for view compatibility
        transaction_data['transaction_type'] = transaction_data['transaction_type'].upper()
        response = self.client.table('transactions').insert(transaction_data).execute()
        return response.data[0]
    
    def get_transactions(self, portfolio_id: str) -> List[Dict]:
        """Get all transactions for a portfolio"""
        response = self.client.table('transactions')\
            .select("*")\
            .eq('portfolio_id', portfolio_id)\
            .order('transaction_date', desc=True)\
            .execute()
        return response.data
    
    def delete_all_transactions(self, portfolio_id: str) -> None:
        """Delete all transactions for a portfolio (holdings view auto-updates)"""
        self.client.table('transactions')\
            .delete()\
            .eq('portfolio_id', portfolio_id)\
            .execute()
    
    # Holdings operations
    def get_holdings(self, portfolio_id: str) -> List[Dict]:
        """Get current holdings for a portfolio"""
        response = self.client.table('holdings')\
            .select("*")\
            .eq('portfolio_id', portfolio_id)\
            .execute()
        return response.data
    
    # Price cache operations
    def cache_price(self, ticker: str, date: str, price_data: Dict) -> Dict:
        """Cache price data to reduce API calls"""
        data = {
            "ticker": ticker,
            "date": date,
            **price_data
        }
        response = self.client.table('price_cache')\
            .upsert(data)\
            .execute()
        return response.data[0]
    
    def get_cached_price(self, ticker: str, date: str) -> Optional[Dict]:
        """Get cached price if available"""
        response = self.client.table('price_cache')\
            .select("*")\
            .eq('ticker', ticker)\
            .eq('date', date)\
            .execute()
        
        return response.data[0] if response.data else None