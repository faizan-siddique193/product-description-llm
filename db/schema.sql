-- Groundwork schema for Neon Postgres (free plan, 1 GB). Managed by Alembic; this file is the readable reference.
-- Every user-owned table carries user_id and every query must filter by it.

create extension if not exists pgcrypto;

create table users (
  id           uuid primary key default gen_random_uuid(),
  email        text unique,
  name         text,
  is_guest     boolean not null default false,
  created_at   timestamptz not null default now(),
  expires_at   timestamptz            -- guests expire after 7 days
);

create table imports (
  id            uuid primary key default gen_random_uuid(),
  user_id       uuid not null references users(id) on delete cascade,
  name          text not null,
  source_name   text,
  column_map    jsonb not null default '{}',
  row_count     int  not null default 0,
  is_sample     boolean not null default false,
  created_at    timestamptz not null default now(),
  expires_at    timestamptz
);
create index on imports (user_id, created_at desc);

create table items (
  id               uuid primary key default gen_random_uuid(),
  import_id        uuid not null references imports(id) on delete cascade,
  user_id          uuid not null references users(id) on delete cascade,
  row_index        int  not null,
  sku              text,
  product          jsonb not null,            -- normalized ProductInput
  input_hash       text  not null,            -- sha256 of canonical product json
  readiness_score  int   not null default 0,  -- 0 to 100
  readiness_flags  jsonb not null default '[]',
  status           text  not null default 'imported'
    check (status in ('imported','needs_input','ready','queued','generated','approved','rejected','exported')),
  created_at       timestamptz not null default now(),
  unique (import_id, row_index)
);
create index on items (user_id, import_id, status);
create index on items (input_hash);

create table generations (
  id             uuid primary key default gen_random_uuid(),
  item_id        uuid not null references items(id) on delete cascade,
  user_id        uuid not null references users(id) on delete cascade,
  model_version  text not null,
  mode           text not null default 'precise' check (mode in ('precise','varied')),
  attempt        int  not null default 1,
  text           text not null,
  verdict        text not null check (verdict in ('verified','review','blocked')),
  metrics        jsonb not null,   -- {word_ground, num_ground, copy_ratio, words}
  trace          jsonb not null,   -- [{start,end,text,kind,found,source_field}]
  flags          jsonb not null default '[]',
  latency_ms     int,
  gpu_ms         int,
  from_cache     boolean not null default false,
  is_precomputed boolean not null default false,  -- sample catalog results from the held-out test split
  created_at     timestamptz not null default now()
);
create index on generations (item_id, created_at desc);

create table reviews (
  id             uuid primary key default gen_random_uuid(),
  item_id        uuid not null references items(id) on delete cascade,
  generation_id  uuid not null references generations(id) on delete cascade,
  user_id        uuid not null references users(id) on delete cascade,
  action         text not null check (action in ('approve','edit','reject','override_blocked')),
  final_text     text,
  edit_ratio     real,             -- normalized edit distance between generated and final text
  reason         text,
  created_at     timestamptz not null default now()
);
create index on reviews (user_id, created_at desc);

-- Cache of generations by input and model, shared across users (inputs are product data, not personal data).
create table gen_cache (
  input_hash     text not null,
  model_version  text not null,
  mode           text not null,
  text           text not null,
  gpu_ms         int,
  created_at     timestamptz not null default now(),
  primary key (input_hash, model_version, mode)
);

-- Daily GPU and call budget. scope is 'global', 'user:<uuid>' or 'ip:<salted hash>'.
create table quota_ledger (
  day       date   not null,
  scope     text   not null,
  gpu_ms    bigint not null default 0,
  calls     int    not null default 0,
  primary key (day, scope)
);

create table api_keys (
  id            uuid primary key default gen_random_uuid(),
  user_id       uuid not null references users(id) on delete cascade,
  name          text not null,
  prefix        text not null,        -- shown in UI, for example gw_live_ab12
  key_hash      text not null unique, -- sha256 of the full key; the key is shown once
  last_used_at  timestamptz,
  revoked_at    timestamptz,
  created_at    timestamptz not null default now()
);

-- Nightly cleanup (GitHub Actions calls POST /v1/maintenance/purge with MAINTENANCE_SECRET):
-- delete from users where is_guest and expires_at < now();
-- delete from gen_cache where created_at < now() - interval '30 days';
-- delete from quota_ledger where day < current_date - 30;
