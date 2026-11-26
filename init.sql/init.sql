-- ============================================================
-- ИНИЦИАЛИЗАЦИЯ БАЗЫ ДАННЫХ Kaiten Analytics
-- Схема: Kaiten
-- ============================================================

-- Создаём схему
CREATE SCHEMA IF NOT EXISTS "Kaiten";

-- Устанавливаем поиск
SET search_path TO "Kaiten";

-- ============================================================
-- 1. ПРОСТРАНСТВА (spaces)
-- ============================================================
DROP TABLE IF EXISTS "Kaiten".spaces CASCADE;
CREATE TABLE "Kaiten".spaces (
    space_id VARCHAR(255) PRIMARY KEY,
    title VARCHAR(500),
    description TEXT,
    created_at TIMESTAMP,
    updated_at TIMESTAMP,
    archived BOOLEAN DEFAULT FALSE,
    raw_data JSONB,
    imported_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_spaces_space_id ON "Kaiten".spaces(space_id);
COMMENT ON TABLE "Kaiten".spaces IS 'Пространства Kaiten';

-- ============================================================
-- 2. ДОСКИ (boards)
-- ============================================================
DROP TABLE IF EXISTS "Kaiten".boards CASCADE;
CREATE TABLE "Kaiten".boards (
    board_id VARCHAR(255) PRIMARY KEY,
    space_id VARCHAR(255) REFERENCES "Kaiten".spaces(space_id),
    title VARCHAR(500) NOT NULL,
    description TEXT,
    created_at TIMESTAMP,
    updated_at TIMESTAMP,
    is_archived BOOLEAN DEFAULT FALSE,
    raw_data JSONB,
    imported_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_boards_board_id ON "Kaiten".boards(board_id);
CREATE INDEX idx_boards_space_id ON "Kaiten".boards(space_id);
COMMENT ON TABLE "Kaiten".boards IS 'Доски Kaiten';

-- ============================================================
-- 3. КОЛОНКИ (columns)
-- ============================================================
DROP TABLE IF EXISTS "Kaiten".columns CASCADE;
CREATE TABLE "Kaiten".columns (
    column_id VARCHAR(255) PRIMARY KEY,
    board_id VARCHAR(255) REFERENCES "Kaiten".boards(board_id),
    title VARCHAR(500) NOT NULL,
    sort_order NUMERIC,
    raw_data JSONB,
    imported_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_columns_column_id ON "Kaiten".columns(column_id);
CREATE INDEX idx_columns_board_id ON "Kaiten".columns(board_id);
COMMENT ON TABLE "Kaiten".columns IS 'Колонки досок Kaiten';

-- ============================================================
-- 4. ПОЛЬЗОВАТЕЛИ (users)
-- ============================================================
DROP TABLE IF EXISTS "Kaiten".users CASCADE;
CREATE TABLE "Kaiten".users (
    user_id VARCHAR(255) PRIMARY KEY,
    name VARCHAR(500) NOT NULL,
    email VARCHAR(255),
    created_at TIMESTAMP,
    updated_at TIMESTAMP,
    raw_data JSONB,
    imported_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_users_user_id ON "Kaiten".users(user_id);
CREATE INDEX idx_users_email ON "Kaiten".users(email);
COMMENT ON TABLE "Kaiten".users IS 'Пользователи Kaiten';

-- ============================================================
-- 5. КАРТОЧКИ (cards)
-- ============================================================
DROP TABLE IF EXISTS "Kaiten".cards CASCADE;
CREATE TABLE "Kaiten".cards (
    card_id VARCHAR(255) PRIMARY KEY,
    title TEXT NOT NULL,
    board_id VARCHAR(255) REFERENCES "Kaiten".boards(board_id),
    column_id VARCHAR(255) REFERENCES "Kaiten".columns(column_id),
    space_id VARCHAR(255) REFERENCES "Kaiten".spaces(space_id),
    task_type VARCHAR(100),
    is_closed BOOLEAN DEFAULT FALSE,
    assignee_id VARCHAR(255) REFERENCES "Kaiten".users(user_id),
    card_type_id VARCHAR(255),
    created_at TIMESTAMP,
    updated_at TIMESTAMP,
    properties JSONB,
    raw_data JSONB,
    imported_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_cards_card_id ON "Kaiten".cards(card_id);
CREATE INDEX idx_cards_board_id ON "Kaiten".cards(board_id);
CREATE INDEX idx_cards_space_id ON "Kaiten".cards(space_id);
CREATE INDEX idx_cards_task_type ON "Kaiten".cards(task_type);
CREATE INDEX idx_cards_assignee_id ON "Kaiten".cards(assignee_id);
COMMENT ON TABLE "Kaiten".cards IS 'Карточки Kaiten';

-- ============================================================
-- 6. ТИПЫ КАРТОЧЕК (card_types)
-- ============================================================
DROP TABLE IF EXISTS "Kaiten".card_types CASCADE;
CREATE TABLE "Kaiten".card_types (
    card_type_id VARCHAR(255) PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    description TEXT,
    raw_data JSONB,
    imported_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_card_types_card_type_id ON "Kaiten".card_types(card_type_id);
COMMENT ON TABLE "Kaiten".card_types IS 'Типы карточек Kaiten';

-- ============================================================
-- 7. ИСТОРИЯ ПЕРЕМЕЩЕНИЙ (card_location_history)
-- ============================================================
DROP TABLE IF EXISTS "Kaiten".card_location_history CASCADE;
CREATE TABLE "Kaiten".card_location_history (
    id SERIAL PRIMARY KEY,
    card_id VARCHAR(255) REFERENCES "Kaiten".cards(card_id),
    from_column_id VARCHAR(255) REFERENCES "Kaiten".columns(column_id),
    to_column_id VARCHAR(255) REFERENCES "Kaiten".columns(column_id),
    moved_at TIMESTAMP,
    user_id VARCHAR(255) REFERENCES "Kaiten".users(user_id),
    raw_data JSONB,
    imported_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(card_id, moved_at)
);

CREATE INDEX idx_location_history_card_id ON "Kaiten".card_location_history(card_id);
CREATE INDEX idx_location_history_moved_at ON "Kaiten".card_location_history(moved_at);
COMMENT ON TABLE "Kaiten".card_location_history IS 'История перемещений карточек';

-- ============================================================
-- 8. ЗНАЧЕНИЯ ПОЛЬЗОВАТЕЛЬСКИХ ПОЛЕЙ (custom_field_values)
-- ============================================================
DROP TABLE IF EXISTS "Kaiten".custom_field_values CASCADE;
CREATE TABLE "Kaiten".custom_field_values (
    id SERIAL PRIMARY KEY,
    field_id VARCHAR(255) UNIQUE,
    field_name VARCHAR(255),
    field_type VARCHAR(50),
    value TEXT,
    card_id VARCHAR(255) REFERENCES "Kaiten".cards(card_id),
    raw_data JSONB,
    imported_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_custom_field_values_field_id ON "Kaiten".custom_field_values(field_id);
CREATE INDEX idx_custom_field_values_card_id ON "Kaiten".custom_field_values(card_id);
COMMENT ON TABLE "Kaiten".custom_field_values IS 'Значения пользовательских полей';

-- ============================================================
-- 9. МАППИНГ ТИПОВ ЗАДАЧ (task_type_mapping)
-- ============================================================
DROP TABLE IF EXISTS "Kaiten".task_type_mapping CASCADE;
CREATE TABLE "Kaiten".task_type_mapping (
    id VARCHAR(50) PRIMARY KEY,
    value VARCHAR(255) NOT NULL,
    custom_property_id VARCHAR(50),
    color INTEGER,
    sort_order NUMERIC,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_task_type_mapping_id ON "Kaiten".task_type_mapping(id);
CREATE INDEX idx_task_type_mapping_custom_property_id ON "Kaiten".task_type_mapping(custom_property_id);
COMMENT ON TABLE "Kaiten".task_type_mapping IS 'Маппинг ID значений типов задач';

-- ============================================================
-- 10. КАЛЕНДАРЬ (calendar)
-- ============================================================
DROP TABLE IF EXISTS "Kaiten".calendar CASCADE;
CREATE TABLE "Kaiten".calendar (
    date DATE PRIMARY KEY,
    year INTEGER,
    month INTEGER,
    day INTEGER,
    week INTEGER,
    quarter INTEGER,
    is_weekend BOOLEAN
);

CREATE INDEX idx_calendar_year ON "Kaiten".calendar(year);
CREATE INDEX idx_calendar_month ON "Kaiten".calendar(month);
CREATE INDEX idx_calendar_week ON "Kaiten".calendar(week);
COMMENT ON TABLE "Kaiten".calendar IS 'Календарь для аналитики';

-- Заполняем календарь (опционально)
INSERT INTO "Kaiten".calendar (date, year, month, day, week, quarter, is_weekend)
SELECT 
    d::DATE as date,
    EXTRACT(YEAR FROM d)::INTEGER as year,
    EXTRACT(MONTH FROM d)::INTEGER as month,
    EXTRACT(DAY FROM d)::INTEGER as day,
    EXTRACT(WEEK FROM d)::INTEGER as week,
    EXTRACT(QUARTER FROM d)::INTEGER as quarter,
    EXTRACT(DOW FROM d) IN (0, 6) as is_weekend
FROM generate_series('2020-01-01'::DATE, '2026-12-31'::DATE, '1 day'::INTERVAL) as d
ON CONFLICT (date) DO NOTHING;

-- ============================================================
-- 11. МАТЕРИАЛИЗОВАННОЕ ПРЕДСТАВЛЕНИЕ (dashboard_data_mv)
-- ============================================================
CREATE MATERIALIZED VIEW IF NOT EXISTS "Kaiten".dashboard_data_mv AS
SELECT 
    c.card_id,
    c.title,
    c.board_id,
    b.title as board_name,
    c.column_id,
    col.title as column_name,
    c.task_type,
    c.is_closed,
    c.created_at,
    c.updated_at,
    c.assignee_id,
    u.name as assignee_name,
    c.space_id,
    s.title as space_name,
    clh.moved_at,
    clh.from_column_id,
    clh.to_column_id,
    DATE_TRUNC('week', clh.moved_at) as week
FROM "Kaiten".cards c
LEFT JOIN "Kaiten".boards b ON c.board_id = b.board_id
LEFT JOIN "Kaiten".columns col ON c.column_id = col.column_id
LEFT JOIN "Kaiten".users u ON c.assignee_id = u.user_id
LEFT JOIN "Kaiten".spaces s ON c.space_id = s.space_id
LEFT JOIN "Kaiten".card_location_history clh ON c.card_id = clh.card_id
WHERE c.task_type IS NOT NULL
WITH NO DATA;

CREATE INDEX idx_dashboard_board_name ON "Kaiten".dashboard_data_mv(board_name);
CREATE INDEX idx_dashboard_task_type ON "Kaiten".dashboard_data_mv(task_type);
CREATE INDEX idx_dashboard_is_closed ON "Kaiten".dashboard_data_mv(is_closed);
CREATE INDEX idx_dashboard_week ON "Kaiten".dashboard_data_mv(week);
COMMENT ON MATERIALIZED VIEW "Kaiten".dashboard_data_mv IS 'Данные для дашборда';

-- ============================================================
-- ПРОВЕРКА
-- ============================================================
SELECT 
    table_schema,
    table_name,
    (SELECT COUNT(*) FROM information_schema.columns 
     WHERE table_schema = 'Kaiten' 
       AND table_name = t.table_name) as column_count
FROM information_schema.tables t
WHERE table_schema = 'Kaiten'
ORDER BY table_name;
/*
#bash
# Копируем файл в контейнер PostgreSQL
docker cp init.sql/init.sql postgres:/docker-entrypoint-initdb.d/init.sql

# Перезапускаем PostgreSQL с очисткой
docker-compose down -v
docker-compose up -d postgres/*
/*
#bash
docker exec -i postgres psql -U admin -d shared_meta < init.sql/init.sql
*/