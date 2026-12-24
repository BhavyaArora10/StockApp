# Stock Prediction and Sentiment Analysis Web App

- LSTM (TensorFlow) forecasts the next 5 trading days from 2 years of Yahoo Finance data
- FinBERT, a pretrained BERT model (ProsusAI/finbert), labels recent Google News headlines
- Chart.js dashboard: price and forecast, backtest, sentiment counts

## Run
```bash
python -m venv venv
source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt
python app.py
![Dashboard](screenshot.png)
```
Open http://127.0.0.1:5000. The first run downloads FinBERT, so it needs internet and takes a while.

## Limitations
The model trains on each request and uses only past prices. Compare its error with the naive
baseline shown on the dashboard. Learning project, not financial advice.
