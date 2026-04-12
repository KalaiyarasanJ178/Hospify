# app.py — HOSPIFY Flask Backend

from flask import Flask, request, jsonify, render_template, session
import numpy as np
import joblib
import os
import json
import csv
from datetime import datetime
import hashlib

app = Flask(__name__)
app.secret_key = "hospify-secret-2026"

MODEL_PATH = os.path.join(os.path.dirname(__file__), "data/hospify_model.pkl")
USERS_CSV  = os.path.join(os.path.dirname(__file__), "data/users.csv")
TOKENS_CSV = os.path.join(os.path.dirname(__file__), "data/tokens.csv")

# ── Load ML model ─────────────────────────────────────────────
try:
    model = joblib.load(MODEL_PATH)
    print("✅ ML model loaded")
except Exception as e:
    model = None
    print(f"⚠️  ML model not found: {e}. Run ml/train_model.py first.")


# ── CSV Helpers ───────────────────────────────────────────────
def read_csv(path):
    if not os.path.exists(path):
        return []
    with open(path, newline="") as f:
        return list(csv.DictReader(f))

def write_csv(path, rows, fieldnames):
    with open(path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

def hash_password(pw):
    return hashlib.sha256(pw.encode()).hexdigest()


# ── Seed default users if CSV missing ─────────────────────────
def seed_users():
    if not os.path.exists(USERS_CSV):
        defaults = [
            {"id":"u1","name":"System Admin",  "email":"admin@hospital.ai",  "password":hash_password("admin123"),  "role":"admin"},
            {"id":"u2","name":"Dr. Sarah Chen","email":"doctor@hospital.ai", "password":hash_password("doctor123"), "role":"doctor"},
            {"id":"u3","name":"Nurse Williams","email":"nurse@hospital.ai",  "password":hash_password("nurse123"),  "role":"nurse"},
            {"id":"u4","name":"John Smith",    "email":"patient@hospital.ai","password":hash_password("patient123"),"role":"patient"},
        ]
        write_csv(USERS_CSV, defaults, ["id","name","email","password","role"])
        print("✅ Default users seeded")

seed_users()


# ══════════════════════════════════════════════════════════════
#  PAGE ROUTES
# ══════════════════════════════════════════════════════════════

@app.route("/")
def index():
    return render_template("login.html")

@app.route("/login")
def login_page():
    return render_template("login.html")

@app.route("/register")
def register_page():
    return render_template("register.html")

@app.route("/dashboard/admin")
def admin_dashboard():
    if session.get("role") != "admin":
        return render_template("login.html")
    return render_template("admin.html")

@app.route("/dashboard/doctor")
def doctor_dashboard():
    if session.get("role") != "doctor":
        return render_template("login.html")
    return render_template("doctor.html")

@app.route("/dashboard/nurse")
def nurse_dashboard():
    if session.get("role") != "nurse":
        return render_template("login.html")
    return render_template("nurse.html")

@app.route("/dashboard/patient")
def patient_dashboard():
    if session.get("role") != "patient":
        return render_template("login.html")
    return render_template("patient.html")


# ══════════════════════════════════════════════════════════════
#  AUTH API
# ══════════════════════════════════════════════════════════════

@app.route("/api/login", methods=["POST"])
def api_login():
    data  = request.json
    email = data.get("email","").strip().lower()
    pw    = data.get("password","")

    users = read_csv(USERS_CSV)
    user  = next((u for u in users if u["email"].lower() == email and u["password"] == hash_password(pw)), None)

    if not user:
        return jsonify({"error": "Invalid credentials"}), 401

    session["user_id"] = user["id"]
    session["name"]    = user["name"]
    session["role"]    = user["role"]
    session["email"]   = user["email"]

    routes = {"admin":"/dashboard/admin","doctor":"/dashboard/doctor","nurse":"/dashboard/nurse","patient":"/dashboard/patient"}
    return jsonify({"success": True, "role": user["role"], "name": user["name"], "redirect": routes[user["role"]]})


@app.route("/api/register", methods=["POST"])
def api_register():
    data  = request.json
    name  = data.get("name","").strip()
    email = data.get("email","").strip().lower()
    pw    = data.get("password","")
    role  = data.get("role","")

    if len(name) < 2:   return jsonify({"error": "Name too short"}), 400
    if len(pw)   < 6:   return jsonify({"error": "Password min 6 chars"}), 400
    if role not in ["admin","doctor","nurse","patient"]:
        return jsonify({"error": "Invalid role"}), 400

    users = read_csv(USERS_CSV)
    if any(u["email"].lower() == email for u in users):
        return jsonify({"error": "Email already registered"}), 409

    new_id = f"u{len(users)+1}"
    new_user = {"id":new_id,"name":name,"email":email,"password":hash_password(pw),"role":role}
    users.append(new_user)
    write_csv(USERS_CSV, users, ["id","name","email","password","role"])

    session["user_id"] = new_id
    session["name"]    = name
    session["role"]    = role
    session["email"]   = email

    routes = {"admin":"/dashboard/admin","doctor":"/dashboard/doctor","nurse":"/dashboard/nurse","patient":"/dashboard/patient"}
    return jsonify({"success": True, "role": role, "name": name, "redirect": routes[role]})


@app.route("/api/logout", methods=["POST"])
def api_logout():
    session.clear()
    return jsonify({"success": True})


@app.route("/api/me")
def api_me():
    if "user_id" not in session:
        return jsonify({"error": "Not logged in"}), 401
    return jsonify({"id": session["user_id"], "name": session["name"], "role": session["role"], "email": session["email"]})


# ══════════════════════════════════════════════════════════════
#  ML PREDICTION API
# ══════════════════════════════════════════════════════════════

@app.route("/api/predict", methods=["POST"])
def predict():
    if not model:
        # Fallback formula if model not trained
        d = request.json
        tokens   = int(d.get("tokens_ahead", 1))
        active   = int(d.get("doctor_active_patients", 1))
        avg      = float(d.get("doctor_avg_consult_time", 12))
        severity = int(d.get("severity_level", 1))
        fallback = round(tokens * avg * 0.6 + active * 2 + severity * 3, 1)
        return jsonify({"predicted_wait_time": fallback, "source": "formula"})

    data     = request.json
    tokens   = int(data.get("tokens_ahead", 1))
    active   = int(data.get("doctor_active_patients", 1))
    avg      = float(data.get("doctor_avg_consult_time", 12))
    severity = int(data.get("severity_level", 1))

    input_arr  = np.array([[tokens, active, avg, severity]])
    prediction = model.predict(input_arr)
    return jsonify({"predicted_wait_time": round(float(prediction[0]), 1), "source": "ml_model"})


# ══════════════════════════════════════════════════════════════
#  DASHBOARD DATA API  (mock-data returns)
# ══════════════════════════════════════════════════════════════

MOCK_DOCTORS = [
    {"id":"d1","name":"Dr. Sarah Chen",    "specialty":"Cardiology",   "fatigueScore":35,"overloadRisk":"low",    "activeTokens":2,"completedToday":12,"avgConsultTime":15},
    {"id":"d2","name":"Dr. James Wilson",  "specialty":"Neurology",    "fatigueScore":68,"overloadRisk":"medium", "activeTokens":4,"completedToday":18,"avgConsultTime":22},
    {"id":"d3","name":"Dr. Aisha Patel",   "specialty":"Pediatrics",   "fatigueScore":82,"overloadRisk":"high",   "activeTokens":5,"completedToday":24,"avgConsultTime":12},
    {"id":"d4","name":"Dr. Michael Torres","specialty":"Orthopedics",  "fatigueScore":45,"overloadRisk":"low",    "activeTokens":1,"completedToday":8, "avgConsultTime":25},
    {"id":"d5","name":"Dr. Emily Zhao",    "specialty":"Emergency",    "fatigueScore":91,"overloadRisk":"high",   "activeTokens":6,"completedToday":30,"avgConsultTime":10},
]

MOCK_TOKENS = [
    {"id":"t1","number":101,"patientName":"John Smith",    "doctorId":"d1","status":"IN_PROGRESS","severity":"medium",  "estimatedWait":0, "createdAt":"09:15"},
    {"id":"t2","number":102,"patientName":"Maria Garcia",  "doctorId":"d1","status":"WAITING",    "severity":"low",     "estimatedWait":15,"createdAt":"09:20"},
    {"id":"t3","number":103,"patientName":"Robert Johnson","doctorId":"d2","status":"CALLED",     "severity":"high",    "estimatedWait":5, "createdAt":"09:25"},
    {"id":"t4","number":104,"patientName":"Lisa Wang",     "doctorId":"d2","status":"WAITING",    "severity":"medium",  "estimatedWait":25,"createdAt":"09:30"},
    {"id":"t5","number":105,"patientName":"Ahmed Hassan",  "doctorId":"d3","status":"WAITING",    "severity":"critical","estimatedWait":0, "createdAt":"09:32"},
    {"id":"t6","number":106,"patientName":"Emily Davis",   "doctorId":"d1","status":"WAITING",    "severity":"low",     "estimatedWait":30,"createdAt":"09:35"},
    {"id":"t7","number":107,"patientName":"James Brown",   "doctorId":"d4","status":"IN_PROGRESS","severity":"medium",  "estimatedWait":0, "createdAt":"09:10"},
    {"id":"t8","number":108,"patientName":"Sarah Miller",  "doctorId":"d3","status":"COMPLETED",  "severity":"low",     "estimatedWait":0, "createdAt":"08:45"},
    {"id":"t9","number":109,"patientName":"David Lee",     "doctorId":"d5","status":"WAITING",    "severity":"high",    "estimatedWait":10,"createdAt":"09:40"},
    {"id":"t10","number":110,"patientName":"Anna Kowalski","doctorId":"d2","status":"WAITING",    "severity":"medium",  "estimatedWait":35,"createdAt":"09:45"},
]

MOCK_EMERGENCIES = [
    {"id":"e1","patientName":"Critical — Bed 4","severity":"critical","description":"Cardiac arrest, CPR initiated",   "timestamp":"09:42","status":"dispatched"},
    {"id":"e2","patientName":"Ahmed Hassan",      "severity":"critical","description":"Severe allergic reaction",       "timestamp":"09:38","status":"pending"},
    {"id":"e3","patientName":"Room 12 Patient",   "severity":"high",    "description":"Post-op hemorrhage",             "timestamp":"09:30","status":"dispatched"},
    {"id":"e4","patientName":"Walk-in",           "severity":"medium",  "description":"Chest pain, vitals unstable",   "timestamp":"09:25","status":"resolved"},
]

QUEUE_CHART = [
    {"time":"8AM", "avgWait":8,  "tokens":12,"emergency":1},
    {"time":"9AM", "avgWait":12, "tokens":24,"emergency":2},
    {"time":"10AM","avgWait":18, "tokens":35,"emergency":1},
    {"time":"11AM","avgWait":22, "tokens":42,"emergency":3},
    {"time":"12PM","avgWait":15, "tokens":30,"emergency":0},
    {"time":"1PM", "avgWait":20, "tokens":38,"emergency":2},
    {"time":"2PM", "avgWait":14, "tokens":28,"emergency":1},
    {"time":"3PM", "avgWait":10, "tokens":20,"emergency":0},
]

CONSULT_TREND = [
    {"day":"Mon","avg":14,"min":8, "max":25},
    {"day":"Tue","avg":16,"min":10,"max":28},
    {"day":"Wed","avg":12,"min":6, "max":22},
    {"day":"Thu","avg":18,"min":11,"max":30},
    {"day":"Fri","avg":15,"min":9, "max":24},
]

TIME_SLOTS = [
    {"id":"s1","time":"10:00 AM","available":True, "doctorName":"Dr. Sarah Chen",    "predictedWait":5},
    {"id":"s2","time":"10:30 AM","available":True, "doctorName":"Dr. Sarah Chen",    "predictedWait":10},
    {"id":"s3","time":"11:00 AM","available":False,"doctorName":"Dr. Sarah Chen",    "predictedWait":0},
    {"id":"s4","time":"11:30 AM","available":True, "doctorName":"Dr. James Wilson",  "predictedWait":15},
    {"id":"s5","time":"12:00 PM","available":True, "doctorName":"Dr. James Wilson",  "predictedWait":8},
    {"id":"s6","time":"01:00 PM","available":True, "doctorName":"Dr. Aisha Patel",   "predictedWait":20},
    {"id":"s7","time":"01:30 PM","available":False,"doctorName":"Dr. Aisha Patel",   "predictedWait":0},
    {"id":"s8","time":"02:00 PM","available":True, "doctorName":"Dr. Michael Torres","predictedWait":5},
]

@app.route("/api/data/dashboard")
def dashboard_data():
    return jsonify({
        "doctors":    MOCK_DOCTORS,
        "tokens":     MOCK_TOKENS,
        "emergencies":MOCK_EMERGENCIES,
        "queueChart": QUEUE_CHART,
        "consultTrend":CONSULT_TREND,
        "timeSlots":  TIME_SLOTS,
    })


# ══════════════════════════════════════════════════════════════
if __name__ == "__main__":
    app.run(debug=True, port=5000)
