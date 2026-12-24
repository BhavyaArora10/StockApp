"""LSTM forecaster: learns next-day log returns from the last 30 days."""
import numpy as np
from tensorflow import keras

WINDOW = 30


def make_windows(series):
    X = np.array([series[i:i + WINDOW] for i in range(len(series) - WINDOW)])
    return X[..., None], series[WINDOW:]


def forecast(close, days=5, epochs=15):
    keras.utils.set_random_seed(42)
    close = np.asarray(close, dtype=float)
    returns = np.diff(np.log(close))
    split = int(len(returns) * 0.8)          # chronological split
    scale = returns[:split].std() or 1.0     # fitted on training data only
    X, y = make_windows(returns / scale)
    cut = split - WINDOW

    model = keras.Sequential([
        keras.layers.Input((WINDOW, 1)),
        keras.layers.LSTM(32),
        keras.layers.Dense(1),
    ])
    model.compile(optimizer="adam", loss="mse")
    model.fit(X[:cut], y[:cut], epochs=epochs, batch_size=32, verbose=0)

    # Backtest: one-day-ahead price on unseen data vs. "same as yesterday"
    pred = model.predict(X[cut:], verbose=0).ravel() * scale
    prev, actual = close[split:-1], close[split + 1:]
    predicted = prev * np.exp(pred)

    window = list(returns[-WINDOW:] / scale)
    price, future = close[-1], []
    for _ in range(days):
        step = model.predict(np.array(window[-WINDOW:])[None, :, None], verbose=0)[0, 0]
        window.append(step)
        price *= np.exp(step * scale)
        future.append(float(price))

    return {
        "forecast": future,
        "actual": actual.tolist(),
        "predicted": predicted.tolist(),
        "mae": float(np.mean(np.abs(predicted - actual))),
        "naive_mae": float(np.mean(np.abs(prev - actual))),
    }
