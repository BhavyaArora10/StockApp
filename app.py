import logging
import re

from flask import Flask, jsonify, render_template, request

from data import DataError, load_prices
from forecast import forecast
from sentiment import news_sentiment

logging.basicConfig(level=logging.INFO)
app = Flask(__name__)


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/analyze")
def analyze():
    ticker = request.args.get("ticker", "").strip().upper()
    if not re.fullmatch(r"[A-Z0-9.\-^=]{1,15}", ticker):
        return jsonify(error="Enter a valid ticker, e.g. AAPL or TCS.NS"), 400
    try:
        close, source = load_prices(ticker)
        result = forecast(close.values)
    except DataError as err:
        return jsonify(error=str(err)), 404
    except Exception:
        app.logger.exception("Forecast failed")
        return jsonify(error="Something went wrong while forecasting. Check the terminal."), 500

    try:
        news = news_sentiment(ticker)
    except Exception:
        app.logger.exception("Sentiment failed")
        news = []

    result.update(
        dates=[d.strftime("%Y-%m-%d") for d in close.index],
        close=close.round(2).tolist(),
        news=news,
        source=source,
    )
    return jsonify(result)


if __name__ == "__main__":
    app.run()
