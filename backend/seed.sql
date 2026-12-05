
INSERT INTO roles (name) VALUES ('admin'), ('staff'), ('user');

INSERT INTO brands (name) VALUES ('Nissan'), ('Hyundai'), ('BYD'), ('Chery'), ('MG'), ('GAC');

INSERT INTO categories (name) VALUES ('Sedan'), ('Electric'), ('SUV'), ('Sport');

INSERT INTO showrooms (name, city) VALUES
('Nasr City', 'Cairo'),
('New Cairo', 'Cairo'),
('6th of October', 'Giza'),
('Alexandria', 'Alexandria');

INSERT INTO cars (brand_id, category_id, model, price, year, image, engine, battery_capacity, horsepower, transmission) VALUES
((SELECT id FROM brands WHERE name = 'Nissan'), (SELECT id FROM categories WHERE name = 'Sedan'), 'Sunny', 800000, 2026, 'images/sunny.png', '1500 CC', NULL, '108 HP', 'Automatic'),
((SELECT id FROM brands WHERE name = 'Hyundai'), (SELECT id FROM categories WHERE name = 'Sedan'), 'Accent RB', 780000, 2026, 'images/accent.png', '1600 CC', NULL, '125 HP', 'Automatic'),
((SELECT id FROM brands WHERE name = 'BYD'), (SELECT id FROM categories WHERE name = 'Electric'), 'Atto 3', 1683400, 2026, 'images/atto.png', NULL, '60.5 KWH', '201 HP', 'Automatic'),
((SELECT id FROM brands WHERE name = 'Chery'), (SELECT id FROM categories WHERE name = 'Sedan'), 'Arrizo 5', 700000, 2026, 'images/arrizo.png', '1500 CC', NULL, '115 HP', 'Automatic'),
((SELECT id FROM brands WHERE name = 'MG'), (SELECT id FROM categories WHERE name = 'Sedan'), '7', 1750000, 2026, 'images/mg.png', '1500 CC', NULL, '185 HP', 'Automatic'),
((SELECT id FROM brands WHERE name = 'Chery'), (SELECT id FROM categories WHERE name = 'SUV'), 'Tiggo 4 Pro', 950000, 2026, 'images/tiggo.png', '1500 CC', NULL, '111 HP', 'Automatic'),
((SELECT id FROM brands WHERE name = 'Hyundai'), (SELECT id FROM categories WHERE name = 'SUV'), 'Tucson', 1500000, 2026, 'images/tucson.png', '1600 CC', NULL, '180 HP', 'Automatic'),
((SELECT id FROM brands WHERE name = 'GAC'), (SELECT id FROM categories WHERE name = 'Sport'), 'Empow', 1095000, 2027, 'images/empow.png', '1500 CC', NULL, '170 HP', 'Automatic'),
((SELECT id FROM brands WHERE name = 'BYD'), (SELECT id FROM categories WHERE name = 'Electric'), 'Song Plus', 1500000, 2026, 'images/song plus.png', NULL, '87.04 KWH', '218 HP', 'Automatic');

INSERT INTO car_showrooms (car_id, showroom_id, stock)
SELECT c.id, s.id, 3 FROM cars c CROSS JOIN showrooms s;