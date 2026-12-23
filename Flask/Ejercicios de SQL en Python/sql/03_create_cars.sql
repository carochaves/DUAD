BEGIN;

CREATE TABLE lyfter_car_rental.cars (
    id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    brand TEXT NOT NULL,
    model TEXT NOT NULL,
    manufacturing_year INTEGER NOT NULL,
    status TEXT NOT NULL DEFAULT 'available',
    CHECK (status IN ('available', 'rented', 'disabled'))
);

INSERT INTO lyfter_car_rental.cars (brand, model, manufacturing_year)
SELECT catalog.brand, catalog.model, 2020 + variants.year_offset
FROM (
    VALUES
        ('Toyota', 'Corolla'),
        ('Toyota', 'RAV4'),
        ('Hyundai', 'Tucson'),
        ('Hyundai', 'Accent'),
        ('Suzuki', 'Swift'),
        ('Suzuki', 'Vitara'),
        ('Nissan', 'Sentra'),
        ('Nissan', 'X-Trail'),
        ('Kia', 'Rio'),
        ('Kia', 'Sportage')
) AS catalog(brand, model)
CROSS JOIN generate_series(0, 4) AS variants(year_offset);

COMMIT;