# Run Instructions

```bash
cd night_shift_fatigue_risk_assistant_local
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
python validate_data.py
python -m streamlit run app.py
```

Then open http://localhost:8501
