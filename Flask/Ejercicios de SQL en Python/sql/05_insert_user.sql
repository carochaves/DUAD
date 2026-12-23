INSERT INTO lyfter_car_rental.users (
    full_name,
    email,
    username,
    password_hash,
    date_of_birth
)
VALUES (
    'Ana Solano',
    'ana.solano@example.com',
    'ana_solano',
    crypt('ClaveDePrueba-Ana', gen_salt('bf')),
    DATE '1998-07-15'
)
RETURNING id, full_name, email, username, date_of_birth, status;