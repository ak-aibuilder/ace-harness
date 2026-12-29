CREATE EXTENSION IF NOT EXISTS vector;
REVOKE CREATE ON SCHEMA public FROM PUBLIC;

-- Only the migration login creates objects. Its defaults cover later migrations.
DO $$
DECLARE
    owner_name text;
BEGIN
    FOREACH owner_name IN ARRAY ARRAY['catalog', 'cart', 'harness', 'sim', 'memory']
    LOOP
        EXECUTE format('CREATE ROLE %I NOLOGIN', owner_name);
        EXECUTE format('CREATE SCHEMA %I', owner_name);
        EXECUTE format('GRANT USAGE ON SCHEMA %I TO %I', owner_name, owner_name);
        EXECUTE format('ALTER DEFAULT PRIVILEGES IN SCHEMA %I
            GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO %I', owner_name, owner_name);
        EXECUTE format('ALTER DEFAULT PRIVILEGES IN SCHEMA %I
            GRANT USAGE ON SEQUENCES TO %I', owner_name, owner_name);
    END LOOP;
END $$;

GRANT USAGE ON SCHEMA sim TO catalog, cart, harness;
ALTER DEFAULT PRIVILEGES IN SCHEMA sim GRANT SELECT ON TABLES TO catalog, cart, harness;

-- Separate logins have no membership in the simulation reader roles.
CREATE ROLE enrichment NOLOGIN;
CREATE ROLE audit NOLOGIN;
GRANT USAGE ON SCHEMA catalog TO enrichment, audit;
