INSERT INTO lyfter_car_rental.cars (brand, model, manufacturing_year)
VALUES ('Honda', 'Civic', 2025)
RETURNING id, brand, model, manufacturing_year, status;