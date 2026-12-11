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
   - Frontend: `VITE_SUPABASE_URL` and `VITE_SUPABASE_PUBLISHABLE_KEY`. Leave `VITE_API_URL` blank for the local Vite proxy or the Docker/Nginx same-origin proxy.
   - Backend: `SUPABASE_URL`, `SUPABASE_PUBLISHABLE_KEY`, and `SUPABASE_JWKS_URL`. The optional `SUPABASE_SECRET_KEY` is only for privileged admin operations and private storage uploads.
   - Optional backend-only Gemini visual observations: `GEMINI_API_KEY` in `backend/.env`. Use a newly generated key stored only on the backend; never place it in frontend variables or source code.

Normal analysis/history writes use the signed-in user's access token with database grants and Row Level Security; they do not require a service-role key. The optional Supabase secret key belongs only in `backend/.env`. Never put it in frontend variables, source code, screenshots, logs, or Git.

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

The Vite development server proxies `/api` requests to FastAPI, so the browser uses the same frontend origin and does not need direct cross-origin API calls. The API health endpoint is `http://localhost:8000/api/health`; interactive API documentation is at `http://localhost:8000/api/docs`.
The health response includes `database_status` (`connected`, `user_scoped`, `schema_missing`, `unavailable`, or `not_configured`) and the number of loaded model checkpoints. `user_scoped` means user-token access is configured; actual table access is validated by each authenticated operation.

### 4. Start the frontend

In another terminal:

```bash
cd frontend
npm install
npm run dev
```

Open the local URL printed by Vite (normally `http://localhost:5173`).

### Start both services together with Docker Compose

After creating `backend/.env`, placing trained checkpoints in `ml/checkpoints/`, and configuring the frontend Supabase values in `frontend/.env`, run this from the repository root:

```powershell
docker compose up --build
```

Open `http://localhost:5173`. Nginx serves the frontend and proxies `/api` to FastAPI; Compose waits for the backend health check before starting the frontend. The backend `.env` is injected only into the backend container and excluded from its Docker build context.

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

Image analysis has two separate tasks and models:

- **Brain MRI:** ResNet-50 predicts glioma, meningioma, no tumor, or pituitary tumor using the brain MRI dataset.
- **Chest X-ray:** a separate ResNet-50 predicts NORMAL or PNEUMONIA using the chest X-ray dataset.

These classifiers only support their matching image type. They are research models and are not clinically validated.

JPEG, PNG, BMP, TIFF, WEBP, and GIF uploads are accepted up to the configured 20 MB limit. Raw datasets and trained checkpoints are intentionally excluded from Git. Train the brain MRI model from the project root:

```powershell
$env:DATASET_ROOT = 'C:\path\to\archive'
$env:MODEL_NAMES = 'ResNet50'
python ml/training/train_all.py
```

Train the chest X-ray model separately:

```powershell
$env:CHEST_XRAY_DATASET_ROOT = 'C:\path\to\chest_xray'
python ml/training/train_chest_xray.py
```

The chest X-ray folder must contain `train/` and `test/`, each with `NORMAL/` and `PNEUMONIA/` subfolders. Checkpoints are saved under `ml/checkpoints/`. Restart the backend after training. Until the matching checkpoint exists, that image task cannot run inference.

An optional separate Gemini visual-observation workflow is available when `GEMINI_API_KEY` is configured in `backend/.env`. It is not a trained classifier, does not return confidence scores, and is not clinically validated. Apply the updated [`docs/supabase_schema.sql`](docs/supabase_schema.sql) to save its separate history records. See [`docs/QUICKSTART.md`](docs/QUICKSTART.md) for dataset paths and endpoint details.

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
