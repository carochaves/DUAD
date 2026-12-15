SELECT id, brand, model, manufacturing_year, status
FROM lyfter_car_rental.cars
WHERE status = 'rented'
ORDER BY id;