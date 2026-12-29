-- Keep the offered sizes stable while assigning existing quantities.
LOCK TABLE sim.sizes IN SHARE ROW EXCLUSIVE MODE;
ALTER TABLE sim.stock ADD COLUMN size text;

UPDATE sim.stock AS stock
SET size = offered.size
FROM (
    SELECT asin, min(size) AS size
    FROM sim.sizes
    GROUP BY asin
    HAVING count(*) = 1
) AS offered
WHERE stock.asin = offered.asin;

DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM sim.stock WHERE size IS NULL) THEN
        RAISE EXCEPTION 'Each existing stock row needs exactly one offered size to migrate'
            USING HINT = 'Reconcile stock for products with zero or multiple sizes before retrying.';
    END IF;
END $$;

ALTER TABLE sim.stock
    DROP CONSTRAINT stock_pkey,
    ADD PRIMARY KEY (asin, size),
    ADD FOREIGN KEY (asin, size) REFERENCES sim.sizes (asin, size);
