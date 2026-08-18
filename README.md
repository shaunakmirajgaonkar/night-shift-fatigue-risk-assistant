# 🌙 NightShift Local

## Night-Shift Fatigue Risk Assistant

A privacy-conscious, local-first operational screening workspace for identifying shift records that may deserve human review based on sleep, consecutive night shifts, commute burden, workload, shift duration, overtime, recovery time, and rest-day gaps.

### Core capabilities
- 0–100 explainable fatigue-risk screening score
- Routine / Watch / High Attention / Urgent Review classification
- Consecutive-night analysis
- Sleep-duration analysis
- Commute and workload screening
- Shift-duration and overtime analysis
- Recovery/rest analysis
- Human review queue
- Factor-level explanations
- CSV validation and scored export
- Plotly analytics
- 100% local processing
- No external APIs

### Run
```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
python validate_data.py
python -m streamlit run app.py
```

Open `http://localhost:8501`.

### Privacy
Use anonymized worker codes. Do not place names, employee IDs, medical records, or unnecessary personal information into public repositories.

### Safety
This is an operational screening tool, not a medical diagnosis, fitness-for-duty assessment, or employment decision system. Scores should be reviewed alongside worker self-report, workplace policy, occupational-health guidance, scheduling controls, and applicable safety procedures.
