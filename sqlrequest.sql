-- Таблица пользователей
CREATE TABLE users (
    user_id SERIAL PRIMARY KEY,
    full_name VARCHAR(200) NOT NULL,
    email VARCHAR(100) UNIQUE NOT NULL,
    phone VARCHAR(20),
    role VARCHAR(50) NOT NULL
);

-- Таблица вендинговых аппаратов
CREATE TABLE vending_machines (
    machine_id SERIAL PRIMARY KEY,
    location_address TEXT NOT NULL,
    machine_model VARCHAR(100) NOT NULL,
    machine_type VARCHAR(20) NOT NULL CHECK (machine_type IN ('Карта', 'Наличные', 'Два вида оплаты')),
    total_revenue DECIMAL(10, 2) DEFAULT 0.00,
    serial_number VARCHAR(50) UNIQUE NOT NULL,
    inventory_number VARCHAR(50) UNIQUE NOT NULL,
    manufacturer VARCHAR(100) NOT NULL,
    manufacture_date DATE NOT NULL,
    commissioning_date DATE NOT NULL,
    last_verification_date DATE,
    verification_interval_months INTEGER,
    machine_resource_hours INTEGER NOT NULL CHECK (machine_resource_hours > 0),
    next_maintenance_date DATE NOT NULL,
    maintenance_time_hours INTEGER NOT NULL CHECK (maintenance_time_hours BETWEEN 1 AND 20),
    status VARCHAR(30) NOT NULL CHECK (status IN ('Работает', 'Вышел из строя', 'В ремонте/на обслуживании')),
    production_country VARCHAR(50) NOT NULL,
    inventory_date DATE NOT NULL,
    last_verification_employee_id INTEGER REFERENCES users(user_id),

    CHECK (manufacture_date <= commissioning_date),
    CHECK (commissioning_date <= CURRENT_DATE),
    CHECK (last_verification_date IS NULL OR last_verification_date >= manufacture_date),
    CHECK (inventory_date >= manufacture_date AND inventory_date <= CURRENT_DATE)
);

-- Таблица товаров
CREATE TABLE products (
    product_id SERIAL PRIMARY KEY,
    product_name VARCHAR(200) NOT NULL,
    description TEXT,
    price DECIMAL(10, 2) NOT NULL CHECK (price > 0),
    quantity_in_stock INTEGER NOT NULL DEFAULT 0 CHECK (quantity_in_stock >= 0),
    min_stock_level INTEGER NOT NULL CHECK (min_stock_level >= 0),
    sales_tendency DECIMAL(10, 2)
);


CREATE TABLE sales (  -- исправлено название с seles на sales
	sale_id SERIAL NOT NULL,
	machine_id INTEGER NOT NULL,
	product_id INTEGER NOT NULL,
	quantity INTEGER NOT NULL,
	sale_amount DECIMAL(10, 2) NOT NULL, -- лучше decimal для денег
	sale_datetime TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP, -- правильный тип даты
	payment_method VARCHAR(20) NOT NULL, -- исправлено название
	PRIMARY KEY (sale_id),
	FOREIGN KEY(machine_id) REFERENCES vending_machines (machine_id),  -- исправлено!
	FOREIGN KEY(product_id) REFERENCES products (product_id)  -- исправлено!
);

-- Таблица обслуживания
CREATE TABLE maintenance (
    maintenance_id SERIAL PRIMARY KEY,
    machine_id INTEGER NOT NULL REFERENCES vending_machines(machine_id),
    maintenance_date DATE NOT NULL DEFAULT CURRENT_DATE,
    work_description TEXT NOT NULL,
    problems TEXT,
    performer_id INTEGER NOT NULL REFERENCES users(user_id)
);


CREATE TABLE tasks (
    id SERIAL PRIMARY KEY,
    machine_id INTEGER REFERENCES vending_machines(id),
    engineer_id INTEGER,  -- или REFERENCES users(id)
    task_type VARCHAR(50) NOT NULL,  -- "Плановое ТО", "Аварийное"
    description TEXT,
    status VARCHAR(50) DEFAULT 'Новая',  -- Новая, В работе, Закрыта, Отменена
    priority VARCHAR(20) DEFAULT 'Средний',  -- Высокий, Средний, Низкий
    due_date DATE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    started_at TIMESTAMP,
    completed_at TIMESTAMP,
    checklist_data JSONB,  -- Для хранения чек-листа
    photos TEXT[],  -- Ссылки на фото
    notes TEXT
);