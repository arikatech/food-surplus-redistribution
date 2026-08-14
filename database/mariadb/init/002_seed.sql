USE food_surplus;

INSERT INTO district (name) VALUES
    ('Central'), ('North'), ('East'), ('South'), ('West');

INSERT INTO food_category (name, storage_type) VALUES
    ('Bakery', 'AMBIENT'),
    ('Prepared Meals', 'CHILLED'),
    ('Fruit and Vegetables', 'AMBIENT'),
    ('Dairy', 'CHILLED'),
    ('Frozen Food', 'FROZEN');

INSERT INTO organisation
    (organisation_id, name, organisation_type, district_id, contact_email)
VALUES
    ('10000000-0000-0000-0000-000000000001', 'Sunrise Bakery', 'DONOR', 1, 'bakery@example.test'),
    ('10000000-0000-0000-0000-000000000002', 'Campus Canteen', 'DONOR', 3, 'canteen@example.test'),
    ('20000000-0000-0000-0000-000000000001', 'Community Kitchen', 'RECIPIENT', 2, 'kitchen@example.test'),
    ('20000000-0000-0000-0000-000000000002', 'Student Support Centre', 'RECIPIENT', 3, 'support@example.test');
