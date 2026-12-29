CREATE TABLE catalog.products (
    asin text PRIMARY KEY,
    title text,
    price_cents bigint CHECK (price_cents >= 0),
    embedding vector(384)
);

CREATE TABLE catalog.product_facets (
    asin text REFERENCES catalog.products,
    facet text,
    value text,
    PRIMARY KEY (asin, facet, value)
);

CREATE TABLE catalog.enrichments (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    asin text NOT NULL REFERENCES catalog.products,
    source_field text NOT NULL,
    model_alias text NOT NULL,
    prompt_version text NOT NULL,
    grounding_score double precision NOT NULL CHECK (grounding_score BETWEEN 0 AND 1),
    attributes jsonb NOT NULL DEFAULT '{}'
);

CREATE TABLE catalog.audits (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    asin text NOT NULL REFERENCES catalog.products,
    findings jsonb NOT NULL DEFAULT '{}'
);

CREATE TABLE catalog.relationships (
    asin text REFERENCES catalog.products,
    related_asin text REFERENCES catalog.products,
    kind text,
    PRIMARY KEY (asin, related_asin, kind)
);

GRANT SELECT ON catalog.products, catalog.product_facets TO enrichment, audit;
GRANT SELECT, INSERT, UPDATE, DELETE ON catalog.enrichments TO enrichment;
GRANT SELECT, INSERT, UPDATE, DELETE ON catalog.audits TO audit;
