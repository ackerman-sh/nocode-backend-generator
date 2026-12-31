# No-Code Backend Generator

**Draw a backend, check how its parts fit together, and generate a Flask or FastAPI project you can inspect.**

## Why I built it

Starting a new API often means repeating the same setup work. I have to choose a framework, connect a database, lay out the files, and make sure the dependencies match. A diagram helps me think through those choices, but I still have to translate it into code.

I wanted the diagram itself to be the starting point for the project.

## How a diagram becomes code

| Stage | What the tool does |
| --- | --- |
| Design | The React editor saves modules, their settings, and the connections between them. |
| Validate | The backend checks the saved design before generation. If a connection or setting is invalid, the editor can show what needs attention. |
| Generate | Framework templates create the project structure, dependencies, and configuration files. |
| Review | Browse the generated files, inspect the generation history, or download the workspace as an archive. |

### Where optional AI fits

The template generator works without an API key. If you enable Gemini, the generator checks proposed files against reserved paths and validates Python syntax. The generation manifest records which files came from templates, which additions were accepted, and which were skipped.

## First project

After starting both services, create a Flask project and save the starter canvas. Generate it with AI disabled, then open the workspace preview and compare the dependency file with the modules on the canvas. This gives you a baseline before adding custom logic.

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
