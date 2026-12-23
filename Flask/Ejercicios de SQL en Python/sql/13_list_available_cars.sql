SELECT id, brand, model, manufacturing_year, status
FROM lyfter_car_rental.cars
WHERE status = 'available'
ORDER BY id;