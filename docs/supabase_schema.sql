-- ============================================================
-- MediVision AI — Supabase PostgreSQL Schema
-- Run this in your Supabase SQL Editor
-- ============================================================

-- Enable UUID extension
create extension if not exists "uuid-ossp";

-- ── Profiles ─────────────────────────────────────────────────────────────────
-- Extends Supabase auth.users with application-level data
create table if not exists public.profiles (
  id          uuid primary key references auth.users(id) on delete cascade,
  full_name   text,
  avatar_url  text,
  role        text not null default 'user' check (role in ('user', 'admin')),
  created_at  timestamptz not null default now(),
  updated_at  timestamptz not null default now()
);

-- Auto-create profile on user sign-up
create or replace function public.handle_new_user()
returns trigger language plpgsql security definer as $$
begin
  insert into public.profiles (id, full_name)
  values (
    new.id,
    coalesce(new.raw_user_meta_data->>'full_name', split_part(new.email, '@', 1))
  )
  on conflict (id) do update
    set full_name = excluded.full_name,
        updated_at = now();
  return new;
end;
$$;

drop trigger if exists on_auth_user_created on auth.users;
create trigger on_auth_user_created
  after insert on auth.users
  for each row execute function public.handle_new_user();

-- ── Analyses ──────────────────────────────────────────────────────────────────
create table if not exists public.analyses (
  id                  uuid primary key default uuid_generate_v4(),
  user_id             uuid not null references auth.users(id) on delete cascade,
  model_name          text not null check (model_name in ('ResNet50', 'VGG16', 'CustomCNN', 'ChestXRayResNet50')),
  image_id            text not null,
  original_filename   text not null,
  predicted_class     text not null,
  predicted_label     text not null,
  confidence          float8 not null check (confidence >= 0 and confidence <= 1),
  probabilities       jsonb not null default '{}',
  gradcam_url         text,
  processed_image_url text,
  inference_time_ms   float8,
  dataset             text not null default 'Brain Tumor MRI',
  disclaimer          text,
  created_at          timestamptz not null default now()
);

-- Keep the accepted model list current for existing installations too.
alter table public.analyses drop constraint if exists analyses_model_name_check;
alter table public.analyses add constraint analyses_model_name_check
  check (model_name in ('ResNet50', 'VGG16', 'CustomCNN', 'ChestXRayResNet50'));

-- Add the report-oriented fields used by the current API. This is safe to rerun
-- against databases created with earlier versions of this schema.
alter table public.analyses
  add column if not exists scan_type text,
  add column if not exists image_path text,
  add column if not exists image_filename text,
  add column if not exists prediction text,
  add column if not exists findings jsonb,
  add column if not exists ai_provider text,
  add column if not exists analysis_status text;

update public.analyses
set scan_type = coalesce(
      scan_type,
      case when model_name = 'ChestXRayResNet50' then 'chest_xray' else 'brain_mri' end
    ),
    image_filename = coalesce(image_filename, original_filename),
    prediction = coalesce(prediction, predicted_class),
    findings = coalesce(
      nullif(findings, '{}'::jsonb),
      jsonb_build_object(
        'predicted_label', predicted_label,
        'probabilities', probabilities,
        'dataset', dataset,
        'disclaimer', disclaimer
      )
    ),
    ai_provider = coalesce(ai_provider, 'PyTorch'),
    analysis_status = coalesce(analysis_status, 'completed');

alter table public.analyses
  alter column scan_type set not null,
  alter column image_filename set not null,
  alter column prediction set not null,
  alter column findings set not null,
  alter column ai_provider set not null,
  alter column analysis_status set not null;

comment on column public.analyses.image_path is
  'Private Storage object path when the source image is persisted; NULL otherwise.';

alter table public.analyses drop constraint if exists analyses_scan_type_check;
alter table public.analyses add constraint analyses_scan_type_check
  check (scan_type in ('brain_mri', 'chest_xray'));
alter table public.analyses drop constraint if exists analyses_analysis_status_check;
alter table public.analyses add constraint analyses_analysis_status_check
  check (analysis_status in ('completed', 'pending', 'failed'));

-- Indexes for common queries
create index if not exists analyses_user_id_idx on public.analyses(user_id);
create index if not exists analyses_created_at_idx on public.analyses(created_at desc);
create index if not exists analyses_model_name_idx on public.analyses(model_name);

-- ── Report generations ──────────────────────────────────────────────────────
create table if not exists public.report_generations (
  id uuid primary key default uuid_generate_v4(),
  user_id uuid not null references auth.users(id) on delete cascade,
  analysis_id uuid not null references public.analyses(id) on delete cascade,
  created_at timestamptz not null default now()
);

create index if not exists report_generations_user_id_idx on public.report_generations(user_id);

-- ── Optional third-party visual observations ────────────────────────────────
create table if not exists public.image_observations (
  id uuid primary key default uuid_generate_v4(),
  user_id uuid not null references auth.users(id) on delete cascade,
  scan_type text not null check (scan_type in ('chest_xray', 'brain_mri')),
  original_filename text not null,
  provider text not null,
  model_name text not null,
  result jsonb not null,
  disclaimer text not null,
  created_at timestamptz not null default now()
);
create index if not exists image_observations_user_id_idx
  on public.image_observations(user_id);
create index if not exists image_observations_created_at_idx
  on public.image_observations(created_at desc);

-- ── Row Level Security ────────────────────────────────────────────────────────
alter table public.profiles enable row level security;
alter table public.analyses enable row level security;
alter table public.report_generations enable row level security;
alter table public.image_observations enable row level security;

-- Profiles: users can only read/update their own profile
drop policy if exists "profiles_select_own" on public.profiles;
create policy "profiles_select_own" on public.profiles
  for select using (auth.uid() = id);

drop policy if exists "profiles_update_own" on public.profiles;
create policy "profiles_update_own" on public.profiles
  for update using (auth.uid() = id);

-- Analyses: users can only access their own analyses
drop policy if exists "analyses_select_own" on public.analyses;
create policy "analyses_select_own" on public.analyses
  for select using (auth.uid() = user_id);

drop policy if exists "analyses_insert_own" on public.analyses;
create policy "analyses_insert_own" on public.analyses
  for insert with check (auth.uid() = user_id);

drop policy if exists "analyses_delete_own" on public.analyses;
create policy "analyses_delete_own" on public.analyses
  for delete using (auth.uid() = user_id);

-- Report generations: users can count and create only their own records
drop policy if exists "report_generations_select_own" on public.report_generations;
create policy "report_generations_select_own" on public.report_generations
  for select using (auth.uid() = user_id);

drop policy if exists "report_generations_insert_own" on public.report_generations;
create policy "report_generations_insert_own" on public.report_generations
  for insert with check (auth.uid() = user_id);

drop policy if exists "image_observations_select_own" on public.image_observations;
create policy "image_observations_select_own" on public.image_observations
  for select using (auth.uid() = user_id);
drop policy if exists "image_observations_insert_own" on public.image_observations;
create policy "image_observations_insert_own" on public.image_observations
  for insert with check (auth.uid() = user_id);
drop policy if exists "image_observations_delete_own" on public.image_observations;
create policy "image_observations_delete_own" on public.image_observations
  for delete using (auth.uid() = user_id);

-- Explicit SQL privileges are required in addition to the RLS policies.
grant usage on schema public to authenticated;
grant select, insert, delete on public.analyses to authenticated;
grant select, update on public.profiles to authenticated;
grant select, insert on public.report_generations to authenticated;
grant select, insert, delete on public.image_observations to authenticated;

-- Admins can read all analyses (for the admin panel)
drop policy if exists "analyses_admin_select_all" on public.analyses;
create policy "analyses_admin_select_all" on public.analyses
  for select using (
    exists (
      select 1 from public.profiles
      where id = auth.uid() and role = 'admin'
    )
  );

-- ── Supabase Storage Buckets ──────────────────────────────────────────────────
-- Run these in Supabase Dashboard > Storage, or via the SQL editor

insert into storage.buckets (id, name, public)
values ('gradcam', 'gradcam', true)
on conflict (id) do nothing;

-- Allow authenticated users to upload to their own folder
drop policy if exists "gradcam_upload_own" on storage.objects;
create policy "gradcam_upload_own" on storage.objects
  for insert with check (
    bucket_id = 'gradcam' and auth.uid()::text = (storage.foldername(name))[1]
  );

-- Allow public read of gradcam images
drop policy if exists "gradcam_public_read" on storage.objects;
create policy "gradcam_public_read" on storage.objects
  for select using (bucket_id = 'gradcam');

-- ── Audit log view (admin only) ───────────────────────────────────────────────
create or replace view public.audit_log as
  select
    a.id,
    a.user_id,
    p.full_name,
    p.role,
    a.model_name,
    a.predicted_class,
    a.confidence,
    a.created_at
  from public.analyses a
  join public.profiles p on p.id = a.user_id
  order by a.created_at desc;

-- Refresh PostgREST configuration and schema after creating tables and policies.
notify pgrst, 'reload config';
notify pgrst, 'reload schema';

-- Only admins can query the audit_log view
-- (enforced at application layer via get_admin_user dependency)

-- ── Helper: get user stats ────────────────────────────────────────────────────
create or replace function public.get_user_stats(uid uuid)
returns table (
  total_analyses bigint,
  most_used_model text,
  most_predicted_class text
) language sql security definer as $$
  select
    count(*) as total_analyses,
    (select model_name from public.analyses where user_id = uid
     group by model_name order by count(*) desc limit 1) as most_used_model,
    (select predicted_class from public.analyses where user_id = uid
     group by predicted_class order by count(*) desc limit 1) as most_predicted_class
  from public.analyses
  where user_id = uid;
$$;
