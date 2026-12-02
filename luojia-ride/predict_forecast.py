"""Run the trained ride DNN in Python and export counts and a trend chart."""
import argparse
import csv
import json
import math
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent


def load_model(path=ROOT / "models/ride_dnn.json"):
    """Load the weights and chronological evaluation exported by training."""
    with Path(path).open(encoding="utf-8") as stream:
        return json.load(stream)


def predict(history, days, model):
    """Predict 1–30 days recursively from at least seven chronological counts."""
    if not isinstance(days, int) or isinstance(days, bool) or not 1 <= days <= model["max_horizon"]:
        raise ValueError("Prediction days must be an integer from 1 to 30.")
    if not 7 <= len(history) <= 181:
        raise ValueError("Provide 7 to 181 daily counts, oldest first.")
    values = []
    for value in history:
        number = float(value)
        if not math.isfinite(number) or number < 0 or number > 999999999 or not number.is_integer():
            raise ValueError("Daily counts must be non-negative integers of at most nine digits.")
        values.append(int(number))
    weights = [np.asarray(layer, dtype=float) for layer in model["weights"]]
    biases = [np.asarray(layer, dtype=float) for layer in model["biases"]]
    center = np.asarray(model["center"], dtype=float)
    spread = np.asarray(model["spread"], dtype=float)
    for _ in range(days):
        window = np.asarray(values[-7:], dtype=float)
        if not window.any():
            values.append(0)
            continue
        scale = max(1.0, float(window.mean()))
        output = (window / scale - center) / spread
        for layer, (weight, bias) in enumerate(zip(weights, biases)):
            output = output @ weight + bias
            if layer < len(weights) - 1:
                output = np.maximum(output, 0)
        raw = float(output[0]) * scale
        if not math.isfinite(raw) or raw > 9007199254740991:
            raise ValueError("Forecast exceeds the safe numeric range. Shorten the horizon.")
        # Match non-negative integer rounding in the browser.
        values.append(max(0, math.floor(raw + 0.5)))
    return values[-days:]


def read_counts(path):
    """Read a UTF-8 CSV containing a count column in chronological order."""
    with Path(path).open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        if "count" not in (reader.fieldnames or []):
            raise ValueError("CSV must contain a count column.")
        return [row["count"] for row in reader]


def save_results(history, predictions, directory):
    """Save predictions.csv and a history/forecast chart without a GUI."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    directory.mkdir(parents=True, exist_ok=True)
    with (directory / "predictions.csv").open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["future_day", "predicted_count"])
        writer.writerows(enumerate(predictions, start=1))
    observed = [int(float(value)) for value in history]
    n = len(observed)
    fig, axis = plt.subplots(figsize=(10, 4.5))
    axis.plot(range(1, n + 1), observed, color="#205840", label="History")
    axis.plot(range(n, n + len(predictions) + 1), [observed[-1], *predictions],
              "--", color="#bc631c", label="DNN forecast")
    axis.axvline(n, color="#999999", linewidth=0.8)
    axis.set(xlabel="Sequential day", ylabel="Ride count", title="LuojiaRide forecast")
    axis.grid(alpha=0.2)
    axis.legend()
    fig.tight_layout()
    fig.savefig(directory / "trend.png", dpi=150)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--history", help="Comma-separated chronological daily counts.")
    source.add_argument("--csv", type=Path, help="UTF-8 CSV with a count column.")
    parser.add_argument("--days", type=int, default=3)
    parser.add_argument("--model", type=Path, default=ROOT / "models/ride_dnn.json")
    parser.add_argument("--output", type=Path, default=ROOT / "output")
    args = parser.parse_args()
    try:
        model = load_model(args.model)
        if args.csv:
            history = read_counts(args.csv)
        elif args.history is not None:
            history = args.history.replace("，", ",").split(",")
        else:
            history = model["demo"]
        predictions = predict(history, args.days, model)
        save_results(history, predictions, args.output)
    except (ValueError, OSError, KeyError) as error:
        parser.error(str(error))
    metrics = model["evaluation"][str(args.days)]["dnn"]
    print("Forecast:", predictions)
    print("Held-out generated-data reference score (1-WAPE): "
          f"{metrics['score_percent']:.2f}%")
    print(f"Held-out MAE: {metrics['mae']:.2f} rides")
    print("Saved:", args.output.resolve())


if __name__ == "__main__":
    main()
