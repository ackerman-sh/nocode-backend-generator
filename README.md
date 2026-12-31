# No-Code Backend Generator

Design a backend in a React canvas, validate module connections and generate a Flask or FastAPI workspace. Inspect generated files in the browser or download a project archive.

## Backend

Use Python 3.13. Run in a local development environment.

```sh
cd backend
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
export FLASK_SECRET_KEY="$(python -c 'import secrets; print(secrets.token_hex(32))')"
export DATABASE_URL=sqlite:///nocode_engine.db
export GEMINI_AUTO_GENERATE=false
python -m flask --app app run --port 5000
```

The app initializes its database on startup. Set DATABASE_URL to your SQLAlchemy connection string to use a separate database. Optional model-assisted generation uses a locally supplied GEMINI_API_KEY. Keep credentials, generated projects and session files local.

## Editor

From a second terminal with Node 22 installed, run the following commands from the repository root.

```sh
cd nocode-frontend
npm ci
npm run dev
```

Open the local Vite URL. The editor expects the API on port 5000. Set VITE_API_BASE_URL to override it. Run `npm run build` for a production frontend build.

## Tests

Run `python -m unittest discover -s tests` from backend with the virtual environment active. Run `npm test` from nocode-frontend.
