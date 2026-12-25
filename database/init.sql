CREATE TABLE IF NOT EXISTS products (
    id SERIAL PRIMARY KEY,
    name VARCHAR(100) NOT NULL UNIQUE,
    description TEXT,
    price NUMERIC(10,2) NOT NULL CHECK (price >= 0),
    stock INTEGER NOT NULL CHECK (stock >= 0)
);

CREATE TABLE IF NOT EXISTS orders (
    id SERIAL PRIMARY KEY,
    product_id INTEGER NOT NULL REFERENCES products(id),
    customer_name VARCHAR(100) NOT NULL,
    quantity INTEGER NOT NULL CHECK (quantity > 0),
    total_price NUMERIC(10,2) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

INSERT INTO products (name, description, price, stock)
VALUES
('Laptop', 'Professional business laptop', 850.00, 20),
('Keyboard', 'Mechanical keyboard', 45.00, 100),
('Mouse', 'Wireless optical mouse', 25.00, 100),
('Monitor', '24-inch HD monitor', 180.00, 30),
('Headphones', 'Wireless headphones', 65.00, 50)
ON CONFLICT (name) DO NOTHING;
