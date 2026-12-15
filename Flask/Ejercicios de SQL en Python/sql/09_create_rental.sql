WITH car_to_rent AS (
    UPDATE lyfter_car_rental.cars AS car
    SET status = 'rented'
    WHERE car.id = 51
      AND car.status = 'available'
      AND EXISTS (
          SELECT 1
          FROM lyfter_car_rental.users AS rental_user
          WHERE rental_user.id = 51
            AND rental_user.status = 'active'
      )
    RETURNING car.id
)
INSERT INTO lyfter_car_rental.rentals (user_id, car_id)
SELECT 51, id
FROM car_to_rent
RETURNING id AS rental_id, user_id, car_id, rental_date, status;