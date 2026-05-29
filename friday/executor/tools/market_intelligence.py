"""
FRIDAY Market Intelligence Module -- Financial Modeling & Forecasting.

Provides real-time stock market data retrieval and moving-average
trend analysis using yfinance.
"""

from __future__ import annotations
import datetime
from smolagents import tool

@tool
def analyze_stock_trend(ticker: str, period: str = "3mo") -> str:
    """
    Retrieve real-time financial data for a stock ticker and calculate
    moving averages (SMA 20, SMA 50) to predict short-term trends.

    Args:
        ticker: The stock ticker symbol (e.g., 'AAPL', 'MSFT', 'TSLA').
        period: The historical period to analyze (e.g., '1mo', '3mo', '1y'). Default is '3mo'.

    Returns:
        A detailed financial analysis report with trend predictions.
    """
    try:
        import yfinance as yf
        import pandas as pd
        import numpy as np
        
        stock = yf.Ticker(ticker)
        hist = stock.history(period=period)
        
        if hist.empty:
            return f"Error: No financial data found for ticker '{ticker}'."
            
        current_price = hist['Close'].iloc[-1]
        
        # Calculate Simple Moving Averages
        hist['SMA_20'] = hist['Close'].rolling(window=20).mean()
        hist['SMA_50'] = hist['Close'].rolling(window=50).mean()
        
        sma_20 = hist['SMA_20'].iloc[-1] if len(hist) >= 20 else None
        sma_50 = hist['SMA_50'].iloc[-1] if len(hist) >= 50 else None
        
        # Calculate Volatility (Daily Returns StdDev)
        daily_returns = hist['Close'].pct_change().dropna()
        volatility = daily_returns.std() * np.sqrt(252) * 100 # Annualized
        
        # Trend prediction logic
        trend = "NEUTRAL"
        if sma_20 and sma_50:
            if sma_20 > sma_50 and current_price > sma_20:
                trend = "STRONG BULLISH (Uptrend)"
            elif sma_20 > sma_50 and current_price < sma_20:
                trend = "WEAK BULLISH (Pullback)"
            elif sma_20 < sma_50 and current_price < sma_20:
                trend = "STRONG BEARISH (Downtrend)"
            elif sma_20 < sma_50 and current_price > sma_20:
                trend = "WEAK BEARISH (Recovery)"
                
        info = stock.info
        name = info.get('shortName', ticker)
        
        report = [
            f"Financial Analysis: {name} ({ticker.upper()})",
            "═" * 50,
            f"Current Price:      ${current_price:,.2f}",
            f"Annual Volatility:  {volatility:.2f}%",
        ]
        
        if sma_20:
            report.append(f"20-Day SMA:         ${sma_20:,.2f}")
        if sma_50:
            report.append(f"50-Day SMA:         ${sma_50:,.2f}")
            
        report.append("-" * 50)
        report.append(f"Trend Prediction:   {trend}")
        
        return "\n".join(report)
        
    except ImportError:
        return "Error: yfinance or pandas not installed."
    except Exception as e:
        return f"Financial modeling error: {e}"
