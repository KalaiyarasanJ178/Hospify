# predict_waittime.py
# Utility to predict wait time from command line or import

import numpy as np
import joblib
import os

MODEL_PATH = os.path.join(os.path.dirname(__file__), "../data/hospify_model.pkl")


def predict_wait(tokens_ahead: int, doctor_active: int, avg_time: float, severity: int) -> float:
    """
    Predict wait time in minutes.

    Parameters
    ----------
    tokens_ahead    : int   – how many patients are ahead in queue
    doctor_active   : int   – doctor's current active patient count
    avg_time        : float – doctor's average consultation time (minutes)
    severity        : int   – patient severity level (1=low, 2=medium, 3=high, 4=critical)

    Returns
    -------
    float – predicted wait time in minutes
    """
    model = joblib.load(MODEL_PATH)
    input_data = np.array([[tokens_ahead, doctor_active, avg_time, severity]])
    prediction = model.predict(input_data)
    return round(float(prediction[0]), 1)


# ── Demo ──────────────────────────────────────────────────────
if __name__ == "__main__":
    examples = [
        (1, 1, 10, 1),
        (4, 3, 15, 2),
        (6, 5, 12, 3),
        (2, 2, 20, 4),
    ]

    print("🏥 HOSPIFY Wait Time Predictor\n")
    print(f"{'Tokens':>7} {'Active':>7} {'AvgTime':>8} {'Severity':>9}  →  {'Predicted':>10}")
    print("─" * 60)

    for tokens, active, avg, sev in examples:
        wait = predict_wait(tokens, active, avg, sev)
        severity_labels = {1: "Low", 2: "Medium", 3: "High", 4: "Critical"}
        print(f"{tokens:>7} {active:>7} {avg:>8} {severity_labels[sev]:>9}  →  {wait:>8.1f} min")
