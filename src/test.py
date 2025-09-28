import yfinance as yf

t = yf.Ticker("AAPL")
# prices = t.history(period="5y")
# print(prices)

print(t.info.get('longName'))