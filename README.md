# 🏥 HOSPIFY
### Hospital Workflow Management System with AI Wait Time Prediction

> GDG Solution Challenge 2026

---

## 🚀 Quick Start

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Train the ML model (REQUIRED — run once)
python ml/train_model.py

# 3. Start the server
python app.py

# 4. Open browser
http://localhost:5000
```

---

## 👤 Demo Credentials

| Role      | Email                  | Password    |
|-----------|------------------------|-------------|
| Admin     | admin@hospital.ai      | admin123    |
| Doctor    | doctor@hospital.ai     | doctor123   |
| Nurse     | nurse@hospital.ai      | nurse123    |
| Patient   | patient@hospital.ai    | patient123  |

---

## 📁 Project Structure

```
hospify/
├── app.py                        ← Flask backend (all routes + API)
├── requirements.txt
├── README.md
│
├── ml/
│   ├── train_model.py            ← Train & save ML model
│   └── predict_waittime.py       ← Standalone prediction utility
│
├── data/
│   ├── hospital_queue_data.csv   ← Training dataset
│   ├── hospify_model.pkl         ← Trained model (generated)
│   ├── users.csv                 ← User accounts (generated)
│   └── tokens.csv                ← Token records (generated)
│
├── templates/
│   ├── login.html                ← Sign in page
│   ├── register.html             ← Registration page
│   ├── admin.html                ← Admin dashboard
│   ├── doctor.html               ← Doctor dashboard
│   ├── nurse.html                ← Nurse station
│   └── patient.html              ← Patient portal
│
└── static/
    ├── css/
    │   └── hospify.css           ← Full design system
    └── js/
        └── hospify.js            ← Shared utilities + chart engine
```

---

## 🤖 ML Model

**Algorithm**: Gradient Boosting Regressor  
**Features**: tokens_ahead, doctor_active_patients, doctor_avg_consult_time, severity_level  
**Target**: actual_wait_time (minutes)  

**API endpoint**: `POST /api/predict`
```json
{
  "tokens_ahead": 4,
  "doctor_active_patients": 3,
  "doctor_avg_consult_time": 15,
  "severity_level": 2
}
```
Response:
```json
{ "predicted_wait_time": 28.4, "source": "ml_model" }
```

> If model isn't trained, Flask falls back to a formula-based estimate automatically.

---

## 🎨 Tech Stack

| Layer     | Technology                             |
|-----------|----------------------------------------|
| Backend   | Python + Flask                         |
| ML        | scikit-learn (Gradient Boosting), numpy, pandas |
| Auth      | Flask sessions + SHA-256 passwords     |
| Database  | CSV files (users.csv, tokens.csv)      |
| Frontend  | Pure HTML + CSS + Vanilla JS           |
| Charts    | Custom canvas-based SVG charts (no deps) |
| Fonts     | Outfit + Space Grotesk + JetBrains Mono |

---

## 📄 License
MIT
