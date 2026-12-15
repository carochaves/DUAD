UPDATE lyfter_car_rental.cars
SET status = 'disabled'
WHERE id = 1
  AND status = 'available'
RETURNING id, brand, model, status;