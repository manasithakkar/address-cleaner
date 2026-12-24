# Address Cleaner
Cleans messy street address lines (rules, or a local Ollama model with rule fallback), can check them with Nominatim when a city is given and stores results in SQLite.

## Run (Windows PowerShell)
    cd backend
    python -m venv .venv; .venv\Scripts\Activate.ps1
    pip install -r requirements.txt
    $env:GEOCODER_USER_AGENT="AddressCleaner/0.1 (your-email)"
    uvicorn app.main:app --reload
API docs: http://localhost:8000/docs. Tests: `python -m pytest`

## Frontend
Needs Node.js. In a second terminal, with the backend running:

    cd frontend
    npm install
    npm run dev

Open http://localhost:5173. Try `sample_data/sample_addresses.csv`.

Optional environment variables: OLLAMA_URL, OLLAMA_MODEL, DATABASE_URL.

## Status and limitations
CSV cleaning uses rules only (1 MB, 5000 rows) and is not saved to history. No analytics or comparison view yet. English street types only; map checks cover Canada. A geocoding match does not prove an address is deliverable.
