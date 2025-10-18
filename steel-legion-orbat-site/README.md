# Steel Legion ORBAT site

Simple Flask scaffold to view and update an ORBAT stored in SQLite.

Getting started (PowerShell):

```powershell
python -m venv venv; .\venv\Scripts\Activate.ps1
pip install -r requirements.txt
python init_db.py
python app.py
```

Open http://127.0.0.1:5000

The API endpoints:
- GET /orbat -> returns JSON list of units
- POST /orbat/update -> replace units (provide JSON list);
  set ORBAT_API_TOKEN in .env or environment to secure.
