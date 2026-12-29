CREATE TABLE harness.users (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    email_hash text NOT NULL UNIQUE
);

CREATE TABLE harness.sessions (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id uuid NOT NULL REFERENCES harness.users,
    created_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE harness.eval_cases (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    scenario jsonb NOT NULL
);

CREATE TABLE harness.benchmark_runs (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    started_at timestamptz NOT NULL DEFAULT now(),
    results jsonb
);
