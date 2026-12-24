"""News headlines scored with FinBERT (BERT fine-tuned on financial text)."""
from functools import lru_cache
from urllib.parse import quote_plus

import feedparser
from transformers import pipeline


@lru_cache(maxsize=1)
def classifier():
    return pipeline("text-classification", model="ProsusAI/finbert")


def news_sentiment(ticker, limit=8):
    url = f"https://news.google.com/rss/search?q={quote_plus(ticker + ' stock')}"
    titles = [e.title for e in feedparser.parse(url).entries[:limit]]
    if not titles:
        return []
    return [{"title": t, "label": r["label"], "score": round(r["score"], 2)}
            for t, r in zip(titles, classifier()(titles))]
