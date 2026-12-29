ALTER TABLE cart.cart_items ADD COLUMN size text;
ALTER TABLE cart.decisions ADD COLUMN size text;

-- Only the upgrade consults simulated sizes. Never guess a shopper's selection.
WITH single_size AS (
    SELECT asin, min(size) AS size
    FROM sim.sizes
    GROUP BY asin
    HAVING count(*) = 1
), sized_items AS (
    UPDATE cart.cart_items AS item
    SET size = offered.size
    FROM single_size AS offered
    WHERE item.asin = offered.asin
)
UPDATE cart.decisions AS decision
SET size = offered.size
FROM single_size AS offered
WHERE decision.asin = offered.asin;

DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM cart.cart_items WHERE size IS NULL)
       OR EXISTS (SELECT 1 FROM cart.decisions WHERE size IS NULL) THEN
        RAISE EXCEPTION 'Existing cart items and decisions need exactly one offered size to migrate'
            USING HINT = 'Automatic backfill uses the sole current size. Use a separate data migration for missing or ambiguous sizes.';
    END IF;
END $$;

ALTER TABLE cart.cart_items
    ALTER COLUMN size SET NOT NULL,
    DROP CONSTRAINT cart_items_pkey,
    ADD PRIMARY KEY (cart_id, asin, size);
ALTER TABLE cart.decisions ALTER COLUMN size SET NOT NULL;

-- NULL applies to the whole product. A one-size variant uses 'one size'.
ALTER TABLE sim.events ADD COLUMN size text;
