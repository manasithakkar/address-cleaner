# Address Cleaner

A full-stack application that cleans inconsistent street addresses, checks them against OpenStreetMap, and uses a locally hosted AI model for address normalization.

Built with **Python, FastAPI, React, TypeScript, and Ollama**.

## Features

- **Address normalization:** Standardizes street names, abbreviations, directions, and unit numbers using deterministic rules.
- **AI-assisted normalization:** Uses a local Ollama model to interpret address input, with automatic fallback to rule-based processing.
- **Address geocoding:** Checks addresses against OpenStreetMap Nominatim when a city is provided.
- **Confidence scoring:** Combines address completeness and geocoding results into a score.
- **CSV processing:** Uploads CSV files and downloads normalized addresses in bulk.
- **Processing history:** Stores individual address results in SQLite and displays recent records.
- **Input validation:** Handles invalid input, missing address components, and unsupported AI output.

## Tech Stack

| Layer | Technologies |
|---|---|
| Frontend | React, TypeScript, Vite, Tailwind CSS |
| Backend | Python, FastAPI, Pydantic |
| Database | SQLite, SQLAlchemy |
| AI | Ollama, Llama 3.2 |
| Geocoding | OpenStreetMap Nominatim |
| Testing | Pytest |

## How It Works

1. Enter a street address and optionally provide a city.
2. Choose rule-based or AI-assisted normalization.
3. The backend extracts and standardizes address components.
4. If a city is provided, the application checks the address using Nominatim.
5. The result includes the normalized address, warnings, geocoding status, and confidence score.
6. Individual results are saved to SQLite and appear in recent history.

## Screenshots

*Screenshots coming soon.*

## Getting Started

### Prerequisites

- Python 3.10+
- Node.js and npm
- Git

Ollama is optional and required only for AI-assisted normalization.

### 1. Clone the repository

```bash
git clone https://github.com/manasithakkar/address-cleaner.git
cd address-cleaner
```

### 2. Start the backend

Open a terminal:

```powershell
cd backend

python -m venv .venv
.venv\Scripts\Activate.ps1

pip install -r requirements.txt

$env:GEOCODER_USER_AGENT="AddressCleaner/0.1 (your-email)"

uvicorn app.main:app --reload
```

The backend runs at `http://localhost:8000`.

API documentation: `http://localhost:8000/docs`

### 3. Start the frontend

Open a second terminal:

```powershell
cd frontend

npm install
npm run dev
```

Open `http://localhost:5173`.

### 4. Enable AI normalization (Optional)

Install Ollama and download the model:

```bash
ollama pull llama3.2:3b
```

Make sure the Ollama service is running.

Optional environment variables:

| Variable | Default |
|---|---|
| `OLLAMA_URL` | `http://localhost:11434` |
| `OLLAMA_MODEL` | `llama3.2:3b` |
| `DATABASE_URL` | `sqlite:///addresses.db` |
| `GEOCODER_USER_AGENT` | `AddressCleaner/0.1` |

## Running Tests

From the backend directory:

```bash
python -m pytest -q
```

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/health` | Check application status |
| POST | `/api/addresses/normalize` | Normalize an address |
| GET | `/api/addresses/{id}` | Retrieve a saved result |
| GET | `/api/history` | Retrieve processing history |
| POST | `/api/batches/clean` | Process a CSV file |

## Current Limitations

- CSV processing currently uses rule-based normalization only.
- CSV uploads are limited to 1 MB and 5,000 rows.
- Geocoding is restricted to Canada.
- Address normalization supports common English street types.
- Geocoding results do not guarantee that an address is deliverable.
- AI processing requires a locally running Ollama service.

## Future Improvements

- AI-assisted CSV processing
