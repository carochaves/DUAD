BEGIN;

CREATE TABLE lyfter_car_rental.rentals (
    id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES lyfter_car_rental.users(id),
    car_id INTEGER NOT NULL REFERENCES lyfter_car_rental.cars(id),
    rental_date DATE NOT NULL DEFAULT CURRENT_DATE,
    status TEXT NOT NULL DEFAULT 'active',
    CHECK (status IN ('active', 'completed', 'cancelled'))
);

CREATE UNIQUE INDEX rentals_one_active_per_car
ON lyfter_car_rental.rentals (car_id)
WHERE status = 'active';

COMMIT;