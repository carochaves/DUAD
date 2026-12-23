BEGIN;

CREATE EXTENSION IF NOT EXISTS pgcrypto;

CREATE TABLE lyfter_car_rental.users (
    id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    full_name TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE,
    username TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    date_of_birth DATE NOT NULL,
    status TEXT NOT NULL DEFAULT 'active',
    CHECK (status IN ('active', 'inactive', 'delinquent'))
);

INSERT INTO lyfter_car_rental.users (
    full_name,
    email,
    username,
    password_hash,
    date_of_birth
)
SELECT
    'Usuario de prueba ' || number,
    'usuario' || number || '@example.com',
    'usuario' || number,
    crypt('PruebaCarRental-' || number, gen_salt('bf')),
    DATE '1990-01-01' + number
FROM generate_series(1, 50) AS seed(number);

COMMIT;