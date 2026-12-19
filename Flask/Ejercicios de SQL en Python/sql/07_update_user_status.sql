UPDATE lyfter_car_rental.users
SET status = 'inactive'
WHERE id = 1
RETURNING id, username, status;