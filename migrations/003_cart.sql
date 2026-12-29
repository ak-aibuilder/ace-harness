CREATE TABLE cart.carts (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id uuid NOT NULL
);

CREATE TABLE cart.cart_items (
    cart_id uuid REFERENCES cart.carts,
    asin text,
    quantity integer NOT NULL CHECK (quantity > 0),
    PRIMARY KEY (cart_id, asin)
);

CREATE TABLE cart.decisions (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    cart_id uuid NOT NULL REFERENCES cart.carts,
    asin text NOT NULL,
    decision text NOT NULL,
    trust_score double precision NOT NULL CHECK (trust_score BETWEEN 0 AND 1)
);
