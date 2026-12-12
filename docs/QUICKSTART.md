## Developer Quick-Start Guide

### Prerequisites
Make sure you have installed:
- **Python 3.11+** — https://python.org
- **Node.js 18+** — https://nodejs.org
- **Git** — https://git-scm.com

---

### Step 1 — Clone

```bash
git clone https://github.com/sumanth-bandla/MediVision-AI.git
cd MediVision-AI
```

---

### Step 2 — Supabase Setup

1. Go to https://supabase.com and create a **new project**
2. In the SQL Editor, run the contents of [`docs/supabase_schema.sql`](../docs/supabase_schema.sql)
   - For an existing installation, also run [`docs/supabase_auth_profile_trigger.sql`](../docs/supabase_auth_profile_trigger.sql) to apply the idempotent profile trigger update.
3. In **Storage**, create a bucket called `gradcam` with **Public** access
4. Configure the local environment files using the **Project URL** and **Publishable key** for the frontend, and the **Project URL**, **Publishable key**, and **JWKS URL** for the backend. A Supabase **Secret key** is optional for privileged admin operations and private storage uploads; keep it backend-only. Leave frontend `VITE_API_URL` blank to use the proxy.
5. Optionally set `GEMINI_API_KEY` in `backend/.env` to enable separate, preliminary Google Gemini visual observations. Keep this key server-side. Do not use a key that has been posted in chat or committed; rotate it first.
6. In **Authentication → URL Configuration**, allow your local frontend URL (for example `http://localhost:5173` and `http://127.0.0.1:5173`) as a redirect URL.

#### Email confirmation

The app never bypasses Supabase Auth or marks a user as authenticated itself. For local development with immediate email/password login, disable **Confirm email** under **Authentication → Sign In / Providers → Email** in the development Supabase project. With confirmation enabled, Supabase intentionally returns no session until the user verifies their address, and the app displays the confirmation/resend flow.

Keep **Confirm email** enabled in production and configure SMTP under the Supabase Authentication email settings. Prefer separate Supabase projects for development and production; this application does not automatically change the project’s confirmation policy.

---

### Step 3 — Backend

```bash
cd backend

# 1. Create .env file
copy .env.example .env
# Edit .env and fill in Supabase URL, publishable key, and JWKS URL

# 2. Install Python packages (once)
pip install -r requirements.txt

# 3. Install PyTorch (CPU version for most machines)
pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu

# 4. Start the backend
python run.py
```

Backend runs at: **http://localhost:8000**
API Docs: **http://localhost:8000/api/docs**

---

### Step 4 — Frontend

```bash
cd frontend

# 1. Create .env file
copy .env.example .env
# Edit .env — set VITE_SUPABASE_URL and VITE_SUPABASE_PUBLISHABLE_KEY

# 2. Install Node packages (once)
npm install

# 3. Start frontend dev server
npm run dev
```

Frontend runs at: **http://localhost:5173**

Normal analysis and history writes use the signed-in user's JWT with Supabase RLS, so they do not require a service-role key. The SQL schema grants authenticated users only the operations allowed by the corresponding ownership policies.

The Vite server proxies `/api` requests to FastAPI. For a one-command combined stack, configure the local environment files and run this from the repository root:

```powershell
docker compose up --build
```

Open **http://localhost:5173**. Nginx serves the frontend and forwards `/api` to the backend container. The backend `.env` is injected only at runtime and excluded from the Docker build.

---

### Step 5 — Train the AI Models

Train the brain MRI model from the project root. To train only the model used by the image-analysis page, select ResNet50:

```bash
cd medivision-ai  # (project root)

# PowerShell — point to your dataset (the default path is auto-detected for this layout)
$env:DATASET_ROOT = 'D:\tech vedh project\jan 1 project\New folder\archive'
$env:CHECKPOINT_DIR = 'backend/checkpoints'

# Linux/Mac
# export DATASET_ROOT=/path/to/archive

# Train the brain MRI ResNet50 checkpoint
python ml/training/train_all.py

# The full architecture comparison can be trained with:
# $env:MODEL_NAMES = 'ResNet50,VGG16,CustomCNN'
```

Train the separate chest X-ray NORMAL/PNEUMONIA model:

```powershell
# The default path is ml/datasets/chest_xray_dataset
$env:CHEST_XRAY_DATASET_ROOT = 'D:\path\to\chest_xray'
$env:CHECKPOINT_DIR = 'backend/checkpoints'
python ml/training/train_chest_xray.py
```

The chest dataset needs `train/` and `test/` folders, each containing `NORMAL/` and `PNEUMONIA/`. The trainer makes a reproducible stratified validation split from `train/`. The MRI loader requires `Training/` and `Testing/` with `glioma/`, `meningioma/`, `notumor/`, and `pituitary/` subfolders. Training rejects missing or mismatched class mappings. Set `CHECKPOINT_DIR=backend/checkpoints` so checkpoints are saved where the backend loads them; restart the backend after training.

The local reproducibility dataset sources used during development are [PranomVignesh/MRI-Images-of-Brain-Tumor](https://huggingface.co/datasets/PranomVignesh/MRI-Images-of-Brain-Tumor) and [MadElf1337/Pneumonia_Images](https://huggingface.co/datasets/MadElf1337/Pneumonia_Images). Dataset files are not tracked in Git. Review source dataset terms and provenance before redistribution or research use; the small chest sample is not evidence of clinical performance.

The separate optional vision endpoint is `POST /api/analyze/observations` with multipart `file` and `scan_type` (`brain_mri` or `chest_xray`). It returns structured, provider-generated observations without a confidence score and stores them in `image_observations` through the signed-in user's JWT and RLS. Set a valid `GEMINI_API_KEY` only in `backend/.env`; never put it in frontend configuration.

---

### Step 6 — Imbalance Experiments (Optional)

```bash
# Point to the HAM10000 skin dataset
set SKIN_DATASET=d:\tech vedh project\jan 1 project\New folder\skin

# Run all 5 imbalance experiments
python ml/experiments/imbalance_research.py
```

Results: `ml/experiments/imbalance_results.json`
Charts: `ml/experiments/figures/`

---

### Common Commands

| Task | Command |
|------|---------|
| Start backend (dev) | `cd backend && python run.py` |
| Start backend (prod) | `cd backend && python run.py --prod` |
| Start frontend | `cd frontend && npm run dev` |
| Start full stack | `docker compose up --build` |
| Build frontend | `cd frontend && npm run build` |
| Train all models | `python ml/training/train_all.py` |
| Evaluate models | `python ml/evaluation/evaluate_all.py` |
| Imbalance experiments | `python ml/experiments/imbalance_research.py` |
| Run API tests | `cd backend && python -m pytest tests/ -v` |

---

### Troubleshooting

**"Model not ready" error**
→ Models must be trained before inference. Run `ml/training/train_all.py` first.

**Supabase 401 errors**
→ Check that `SUPABASE_JWKS_URL` in `backend/.env` points to your project's Auth JWKS endpoint (`https://<project-ref>.supabase.co/auth/v1/.well-known/jwks.json`).

**`PGRST205` — PostgREST cannot find `public.analyses`**
→ Confirm frontend and backend use the same Supabase project. In that project's SQL Editor, check `select to_regclass('public.analyses');`. If it returns `NULL`, inspect the existing schema before applying `docs/supabase_schema.sql`. If it returns `public.analyses`, verify `public` is exposed in Data API settings and authenticated has the required table grants. Then run `NOTIFY pgrst, 'reload config';` followed by `NOTIFY pgrst, 'reload schema';` in the same project's SQL Editor and wait for execution to finish. Retry the save, then open My Analysis History. If `PGRST205` persists, verify the SQL Editor project and the exact Supabase project URL used by the running backend match; rerunning the browser request alone cannot refresh the database schema cache.

**CORS errors in browser**
→ Make sure `ALLOWED_ORIGINS` in `backend/.env` includes your frontend URL.

**GPU not detected**
→ Set `DEVICE=cpu` in `backend/.env`. CPU inference is slower but works fine.

**Out of memory during training**
→ Reduce `BATCH_SIZE` (try 8 or 16). Set in `ml/training/train_all.py` or via env var.
