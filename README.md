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
MediVision-AI/                         # Main project folder
├── backend/                           # FastAPI backend
│   ├── app/
│   │   ├── api/                       # API route handlers
│   │   │   ├── analyze.py
│   │   │   ├── dashboard.py
│   │   │   ├── history.py
│   │   │   └── models.py
│   │   ├── core/                      # Configuration and security
│   │   │   ├── config.py
│   │   │   └── security.py
│   │   ├── database/
│   │   │   └── supabase_client.py
│   │   ├── ml/
│   │   │   └── model_registry.py
│   │   ├── models/
│   │   ├── schemas/
│   │   │   └── models.py
│   │   ├── services/                  # Analysis, persistence, reports, vision
│   │   │   ├── analysis_service.py
│   │   │   ├── pending_analysis_store.py
│   │   │   ├── report_service.py
│   │   │   └── vision_service.py
│   │   ├── utils/
│   │   │   └── image_utils.py
│   │   └── main.py                    # FastAPI application entry point
│   ├── tests/
│   │   ├── test_api.py
│   │   ├── test_ml.py
│   │   └── test_persistence.py
│   ├── checkpoints/                   # Inference weights stored with Git LFS
│   ├── .env.example                   # Copy to .env; keep .env private
│   ├── Dockerfile
│   ├── requirements.txt
│   └── run.py
├── docs/                              # Setup and database documentation
│   ├── QUICKSTART.md
│   ├── env_template.txt
│   ├── supabase_auth_profile_trigger.sql
│   └── supabase_schema.sql
├── frontend/                          # React + TypeScript + Vite frontend
│   ├── src/
│   │   ├── components/
│   │   │   ├── layout/
│   │   │   │   └── DashboardLayout.tsx
│   │   │   └── ui/
│   │   │       ├── LoadingScreen.tsx
│   │   │       └── RateLimitNotice.tsx
│   │   ├── hooks/
│   │   │   ├── useAuth.ts
│   │   │   └── useAuthRateLimitCooldown.ts
│   │   ├── pages/                     # Application screens
│   │   │   ├── AdminPage.tsx
│   │   │   ├── AIExplanationPage.tsx
│   │   │   ├── AnalyzePage.tsx
│   │   │   ├── DashboardPage.tsx
│   │   │   ├── DatasetPage.tsx
│   │   │   ├── ForgotPasswordPage.tsx
│   │   │   ├── HelpPage.tsx
│   │   │   ├── HistoryDetailPage.tsx
│   │   │   ├── HistoryPage.tsx
│   │   │   ├── LandingPage.tsx
│   │   │   ├── LoginPage.tsx
│   │   │   ├── ModelLabPage.tsx
│   │   │   ├── ProfilePage.tsx
│   │   │   ├── RegisterPage.tsx
│   │   │   ├── ReportsPage.tsx
│   │   │   ├── ResetPasswordPage.tsx
│   │   │   └── SettingsPage.tsx
│   │   ├── services/                  # API, Supabase, and routing helpers
│   │   │   ├── analysisRouting.ts
│   │   │   ├── api.ts
│   │   │   └── supabase.ts
│   │   ├── store/
│   │   │   └── authStore.ts
│   │   ├── types/
│   │   │   └── index.ts
│   │   ├── utils/
│   │   │   └── medicalLabels.ts
│   │   ├── App.tsx
│   │   ├── index.css
│   │   └── main.tsx
│   ├── .env.example                   # Frontend environment template
│   ├── package.json
│   ├── vercel.json                    # Frontend SPA routing
│   └── vite.config.ts
├── ml/                                # Training and evaluation code
│   ├── checkpoints/                   # Local trained models; excluded from Git
│   ├── datasets/                      # Local training data; excluded from Git
│   ├── experiments/                   # Local experiment outputs
│   ├── evaluation/
│   │   └── evaluate_all.py
│   ├── preprocessing/
│   │   └── dataset_loader.py
│   └── training/
│       ├── train_all.py
│       └── train_chest_xray.py
├── archive/                           # Local dataset files, if present
├── datasets/                          # Additional project data, if present
├── docker-compose.yml                 # Run backend and frontend with Docker
├── vercel.json                        # Optional Vercel multi-service routing
├── .gitignore
└── README.md
```

The tree lists the main source folders and screens; generated folders such as `node_modules/`, `dist/`, Python caches, and local `.env` files are omitted. Two inference checkpoints are stored with Git LFS under `backend/checkpoints/`; use `git lfs pull` after cloning. Private datasets and environment files are not included.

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
git lfs pull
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

After creating `backend/.env`, placing inference checkpoints in `backend/checkpoints/`, and configuring the frontend Supabase values in `frontend/.env`, run this from the repository root:

```powershell
docker compose up --build
```

Open `http://localhost:5173`. Nginx serves the frontend and proxies `/api` to FastAPI; Compose waits for the backend health check before starting the frontend. The backend `.env` is injected only into the backend container and excluded from its Docker build context.

## Deploy to Vercel

The shared URL [`https://medi-vision-ai-bice.vercel.app/`](https://medi-vision-ai-bice.vercel.app/) currently serves the frontend. As verified on 2026-12-11, its `/api/health` path returns the frontend page rather than FastAPI JSON; do not use that URL as the backend API.

The two available inference checkpoints are stored with Git LFS inside `backend/checkpoints/`, within the backend service root. Enable Git LFS in Vercel under **Project Settings → Git** before deploying. The root [`vercel.json`](vercel.json) routes `/api/*` to FastAPI and other paths to Vite. A successful frontend build alone does not confirm that the backend or its model dependencies deployed successfully.

### Recommended: Vercel frontend with a Docker backend

1. Deploy the `backend/` Docker service to a Docker-capable host or VM. The included model files are in the backend checkpoint directory:
   - `ResNet50_brain_tumor_best.pt`
   - `ChestXRayResNet50_chest_xray_best.pt`

   The model files are tracked with Git LFS. Do not commit private datasets or environment files to Git. The included `docker-compose.yml` mounts `backend/checkpoints/` into the backend container.
2. Set these backend-only environment variables on the host using `backend/.env.example` as a reference:
   - `SUPABASE_URL`
   - `SUPABASE_PUBLISHABLE_KEY`
   - `SUPABASE_JWKS_URL` — `https://<project-ref>.supabase.co/auth/v1/.well-known/jwks.json`
   - `CHECKPOINT_DIR=/app/checkpoints`
   - `ALLOWED_ORIGINS` — JSON array with the exact Vercel frontend origin, such as `["https://your-project.vercel.app"]`
   - `DEVICE=cpu` and `DEBUG=false` for a CPU host
   - Optional `GEMINI_API_KEY`; keep it backend-only
3. Give the backend a public HTTPS origin, for example `https://api.example.com`. Verify `https://api.example.com/api/health` returns JSON and reports the expected models loaded.
4. In Vercel, import the repository and set **Root Directory** to `frontend`. Configure:

   | Variable | Value |
   | --- | --- |
   | `VITE_SUPABASE_URL` | Supabase Project URL |
   | `VITE_SUPABASE_PUBLISHABLE_KEY` | Supabase publishable/anon key |
   | `VITE_API_URL` | Backend HTTPS origin, e.g. `https://api.example.com` (no `/api` suffix) |

   Only public Supabase values belong in `VITE_*` variables. Never add a service-role key, `SUPABASE_SECRET_KEY`, or `GEMINI_API_KEY` to frontend variables. Use the `frontend/vercel.json` SPA fallback for browser routes.
5. In Supabase **Authentication → URL Configuration**, add the deployed frontend URL to the allowed redirect URLs. Ensure the backend CORS allow-list contains the exact frontend origin.
6. After deploying, sign in and test MRI analysis, chest X-ray analysis, saving, and history retrieval. Test Gemini observations only if a valid backend `GEMINI_API_KEY` is configured.

The backend accepts images up to 20 MB and may need up to two minutes for inference. Grad-CAM files are stored on temporary local disk, so use one backend instance unless those files are moved to shared storage.

### Optional: one Vercel project with two services

To try the single-project setup, push the repository including the root `vercel.json` to GitHub, import the **repository root** into Vercel, and select the **Services** preset. `/api/*` is routed to FastAPI; other paths are routed to Vite. Leave `VITE_API_URL` blank to use this same-origin route.

The ResNet-50 MRI and chest X-ray models have checkpoints. VGG16 and CustomCNN training code is present, but their trained checkpoints and a fair three-model comparison are not yet included. The deployment also needs to pass Vercel's Python/PyTorch package, memory, and execution-time limits. Check `/api/health` after deployment to confirm both available models loaded.

For Vercel's current Vite and Git integration instructions, see [Vite on Vercel](https://vercel.com/docs/frameworks/frontend/vite) and [Deploying Git Repositories](https://vercel.com/docs/git).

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

JPEG, PNG, BMP, TIFF, WEBP, and GIF uploads are accepted up to the configured 20 MB limit. Raw datasets are excluded from Git. Train the brain MRI model from the project root:

```powershell
$env:DATASET_ROOT = 'C:\path\to\archive'
$env:MODEL_NAMES = 'ResNet50'
$env:CHECKPOINT_DIR = 'backend/checkpoints'
python ml/training/train_all.py
```

Train the chest X-ray model separately:

```powershell
$env:CHEST_XRAY_DATASET_ROOT = 'C:\path\to\chest_xray'
$env:CHECKPOINT_DIR = 'backend/checkpoints'
python ml/training/train_chest_xray.py
```

The chest X-ray folder must contain `train/` and `test/`, each with `NORMAL/` and `PNEUMONIA/` subfolders. Training checkpoints are saved to `backend/checkpoints/` with the environment setting above. Restart the backend after training. Until the matching checkpoint exists, that image task cannot run inference.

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

Check that trained checkpoint files exist in `backend/checkpoints/`, run `git lfs pull` if you cloned the repository, then restart the backend. VGG16 and CustomCNN require their own trained checkpoint files before inference is available for those models.

Generated experiment results, Python caches, frontend build output, and local environment files are ignored by Git.

## Security and medical-use notice

- Authentication is handled by Supabase; protected API requests require a valid Supabase access token.
- Keep the Supabase secret key server-side and use Row-Level Security for user data.
- Configure CORS, redirect URLs, and email delivery for the environments you deploy.
- Outputs are experimental model predictions and must not guide patient care.

See [`docs/QUICKSTART.md`](docs/QUICKSTART.md) for additional setup notes and troubleshooting.
