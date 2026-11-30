# MediVision AI

MediVision AI is a research and education platform for experimenting with medical-image classification, model comparisons, and Grad-CAM visual explanations.

> **Important:** This project is not clinically validated and must not be used to diagnose, prevent, or treat a medical condition. It is not a substitute for advice from a qualified healthcare professional.

## Features

- React and TypeScript web application with protected dashboard routes.
- Supabase email/password authentication and persistent sessions.
- FastAPI backend with Supabase bearer-token validation.
- Medical image analysis endpoints, model comparison, and Grad-CAM explanations.
- User-scoped history using Supabase Row-Level Security.
- PyTorch training and evaluation scripts, including imbalance research utilities.

## Technology

- Frontend: React 18, TypeScript, Vite, Tailwind CSS
- Backend: Python, FastAPI, Pydantic
- ML: PyTorch, Torchvision, OpenCV, scikit-learn
- Authentication and database: Supabase

## Repository layout

```text
backend/       FastAPI application and API tests
docs/          Supabase SQL setup and environment reference
frontend/      React application
ml/            Model training, evaluation, and preprocessing
```

Datasets and trained model weights are not included. Do not commit private datasets, local environment files, or model checkpoints.

## Requirements

- Python 3.11 or newer
- Node.js 18 or newer and npm
- A Supabase project for authentication and database-backed features
- Optional: a compatible GPU and local datasets for model training

## Setup

### 1. Clone the repository

```bash
git clone https://github.com/sumanth-bandla/MediVision-AI.git
cd MediVision-AI
```

### 2. Configure Supabase

1. Create a Supabase project.
2. Run [`docs/supabase_schema.sql`](docs/supabase_schema.sql) in the Supabase SQL Editor.
3. For an existing installation, also apply [`docs/supabase_auth_profile_trigger.sql`](docs/supabase_auth_profile_trigger.sql).
4. Add your local frontend URLs to the Supabase Auth redirect URL allow-list.
5. Create local environment files from the provided examples:

   **PowerShell**

   ```powershell
   Copy-Item frontend/.env.example frontend/.env
   Copy-Item backend/.env.example backend/.env
   ```

   **macOS/Linux**

   ```bash
   cp frontend/.env.example frontend/.env
   cp backend/.env.example backend/.env
   ```

6. Fill in the placeholders in those local files:
   - Frontend: `VITE_SUPABASE_URL`, `VITE_SUPABASE_PUBLISHABLE_KEY`, and `VITE_API_URL`.
   - Backend: `SUPABASE_URL`, `SUPABASE_PUBLISHABLE_KEY`, `SUPABASE_SECRET_KEY`, and `SUPABASE_JWKS_URL`.

The Supabase secret key belongs only in `backend/.env`. Never put it in frontend variables, source code, screenshots, logs, or Git.

For immediate email/password login in a development Supabase project, disable **Confirm email** in the Supabase Auth settings. Keep email confirmation enabled in production and configure SMTP for reliable delivery. The application does not bypass Supabase's confirmation policy.

### 3. Start the backend

```powershell
cd backend
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

On macOS/Linux, activate the environment with `source .venv/bin/activate`.

The API health endpoint is `http://localhost:8000/api/health`; interactive API documentation is at `http://localhost:8000/api/docs`.
The health response includes `database_status` (`connected`, `schema_missing`, `unavailable`, or `not_configured`) and the number of loaded model checkpoints.

### 4. Start the frontend

In another terminal:

```bash
cd frontend
npm install
npm run dev
```

Open the local URL printed by Vite (normally `http://localhost:5173`).

## Validation

Run frontend checks from `frontend/`:

```bash
npm test
npm run build
```

Run backend tests from `backend/`:

```bash
python -m pytest
```

## Models and datasets

The classifier currently supports brain MRI images. Uploads may use JPEG, PNG, BMP, TIFF, WEBP, or GIF, up to the configured 20 MB limit. Other file types and unrelated images are not supported for meaningful classification.

Raw datasets and trained checkpoints are intentionally excluded from Git. Provide the brain tumor dataset in the expected `archive/Training` and `archive/Testing` layout, then train the models from the project root:

```powershell
$env:DATASET_ROOT = 'C:\path\to\archive'
python ml/training/train_all.py
```

Training all three models can take several hours, depending on the machine. Checkpoints are written to `ml/checkpoints/`; restart the backend after training so it loads them. Without compatible checkpoints, the analysis endpoint cannot make predictions.

## Troubleshooting

### “Could not reach Supabase Auth”

- Confirm `SUPABASE_URL` in `backend/.env` is the project URL, such as `https://<project-ref>.supabase.co`, with no trailing slash.
- Confirm `SUPABASE_PUBLISHABLE_KEY` in `backend/.env` matches the same Supabase project as `VITE_SUPABASE_URL` and `VITE_SUPABASE_PUBLISHABLE_KEY` in `frontend/.env`.
- Check that the backend machine can reach the internet and that a firewall or proxy is not blocking the Supabase URL.
- Restart the backend after changing environment variables. Never put the backend secret key in frontend settings or Git.

### Database status is `schema_missing`

Run [`docs/supabase_schema.sql`](docs/supabase_schema.sql) in the Supabase SQL Editor, then check `/api/health` again. The REST API connection cannot create database tables.

### No models are available

Check that trained checkpoint files exist in `ml/checkpoints/`, then restart the backend. The repository does not include model weights or private datasets.

Generated experiment results, Python caches, frontend build output, and local environment files are ignored by Git.

## Security and medical-use notice

- Authentication is handled by Supabase; protected API requests require a valid Supabase access token.
- Keep the Supabase secret key server-side and use Row-Level Security for user data.
- Configure CORS, redirect URLs, and email delivery for the environments you deploy.
- Outputs are experimental model predictions and must not guide patient care.

See [`docs/QUICKSTART.md`](docs/QUICKSTART.md) for additional setup notes and troubleshooting.
