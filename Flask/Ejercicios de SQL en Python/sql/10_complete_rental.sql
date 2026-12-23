WITH completed_rental AS (
    UPDATE lyfter_car_rental.rentals
    SET status = 'completed'
    WHERE id = 1
      AND status = 'active'
    RETURNING id, car_id, status
)
UPDATE lyfter_car_rental.cars AS car
SET status = 'available'
FROM completed_rental AS rental
WHERE car.id = rental.car_id
RETURNING rental.id AS rental_id,
          rental.status AS rental_status,
          car.id AS car_id,
          car.status AS car_status;