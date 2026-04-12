# train_model.py
# Run this ONCE to train and save the model: python ml/train_model.py

import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.linear_model import LinearRegression
from sklearn.ensemble import GradientBoostingRegressor
from sklearn.metrics import mean_absolute_error, r2_score
import joblib
import os

# ── Load dataset ──────────────────────────────────────────────
DATA_PATH = os.path.join(os.path.dirname(__file__), "../data/hospital_queue_data.csv")
MODEL_PATH = os.path.join(os.path.dirname(__file__), "../data/hospify_model.pkl")

data = pd.read_csv(DATA_PATH)

print(f"✅ Dataset loaded: {len(data)} rows")
print(data.head())

# ── Features & Target ─────────────────────────────────────────
X = data[["tokens_ahead", "doctor_active_patients", "doctor_avg_consult_time", "severity_level"]]
y = data["actual_wait_time"]

# ── Split ─────────────────────────────────────────────────────
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

# ── Train ─────────────────────────────────────────────────────
# Using Gradient Boosting for better accuracy than plain Linear Regression
model = GradientBoostingRegressor(n_estimators=100, learning_rate=0.1, max_depth=3, random_state=42)
model.fit(X_train, y_train)

# ── Evaluate ──────────────────────────────────────────────────
y_pred = model.predict(X_test)
mae = mean_absolute_error(y_test, y_pred)
r2  = r2_score(y_test, y_pred)

print(f"\n📊 Model Evaluation:")
print(f"   MAE  : {mae:.2f} minutes")
print(f"   R²   : {r2:.4f}")

# Feature importance
importances = dict(zip(X.columns, model.feature_importances_))
print(f"\n🔍 Feature Importances:")
for feat, imp in sorted(importances.items(), key=lambda x: -x[1]):
    print(f"   {feat}: {imp:.3f}")

# ── Save ──────────────────────────────────────────────────────
joblib.dump(model, MODEL_PATH)
print(f"\n✅ Model saved → {MODEL_PATH}")
