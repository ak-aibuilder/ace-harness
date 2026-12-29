CREATE TABLE sim.sizes (
    asin text,
    size text,
    synthetic boolean NOT NULL DEFAULT true CHECK (synthetic),
    generator_version text NOT NULL,
    seed bigint NOT NULL,
    PRIMARY KEY (asin, size)
);

CREATE TABLE sim.stock (
    asin text PRIMARY KEY,
    quantity integer NOT NULL CHECK (quantity >= 0),
    synthetic boolean NOT NULL DEFAULT true CHECK (synthetic),
    generator_version text NOT NULL,
    seed bigint NOT NULL
);

CREATE TABLE sim.events (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    asin text NOT NULL,
    event jsonb NOT NULL,
    synthetic boolean NOT NULL DEFAULT true CHECK (synthetic),
    generator_version text NOT NULL,
    seed bigint NOT NULL
);
