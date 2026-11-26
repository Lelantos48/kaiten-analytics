-- ============================================================
-- ТАБЛИЦЫ ДЛЯ KAITEN ANALYTICS В СХЕМЕ "Kaiten"
-- ============================================================

-- Создаем схему если не существует (с большой буквы)
CREATE SCHEMA IF NOT EXISTS "Kaiten";

-- ============================================================
-- 1. ПРОСТРАНСТВА
-- ============================================================
DROP TABLE IF EXISTS "Kaiten".spaces CASCADE;
CREATE TABLE "Kaiten".spaces (
    id SERIAL PRIMARY KEY,
    space_id INTEGER NOT NULL UNIQUE,
    uid VARCHAR(255),
    title VARCHAR(500) NOT NULL,
    name VARCHAR(500),
    description TEXT,
    company_id INTEGER,
    created_at TIMESTAMP,
    updated_at TIMESTAMP,
    archived BOOLEAN DEFAULT FALSE,
    path VARCHAR(500),
    parent_entity_uid VARCHAR(255),
    access VARCHAR(50),
    work_calendar_id INTEGER,
    icon_type VARCHAR(50),
    icon_value VARCHAR(255),
    icon_color INTEGER,
    author_uid VARCHAR(255),
    sort_order NUMERIC(10, 4),
    is_private BOOLEAN DEFAULT FALSE,
    raw_data JSONB,
    imported_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_spaces_space_id ON "Kaiten".spaces(space_id);
CREATE INDEX idx_spaces_company_id ON "Kaiten".spaces(company_id);
CREATE INDEX idx_spaces_archived ON "Kaiten".spaces(archived);

COMMENT ON TABLE "Kaiten".spaces IS 'Пространства Kaiten';


-- ============================================================
-- 2. ДОСКИ
-- ============================================================
DROP TABLE IF EXISTS "Kaiten".boards CASCADE;
CREATE TABLE "Kaiten".boards (
    id SERIAL PRIMARY KEY,
    board_id INTEGER NOT NULL UNIQUE,
    uid VARCHAR(255),
    title VARCHAR(500) NOT NULL,
    space_id INTEGER NOT NULL,
    space_name VARCHAR(500),
    description TEXT,
    created_at TIMESTAMP,
    updated_at TIMESTAMP,
    default_card_type_id INTEGER,
    email_key VARCHAR(255),
    move_parents_to_done BOOLEAN DEFAULT TRUE,
    first_image_is_cover BOOLEAN DEFAULT FALSE,
    reset_lane_spent_time BOOLEAN DEFAULT FALSE,
    backward_moves_enabled BOOLEAN DEFAULT FALSE,
    hide_done_policies BOOLEAN DEFAULT FALSE,
    hide_done_policies_in_done_column BOOLEAN DEFAULT FALSE,
    automove_cards BOOLEAN DEFAULT FALSE,
    auto_assign_enabled BOOLEAN DEFAULT TRUE,
    external_id VARCHAR(255),
    import_uid VARCHAR(255),
    locked BOOLEAN DEFAULT FALSE,
    sort_order NUMERIC(10, 4),
    board_type INTEGER,
    primary_path BOOLEAN DEFAULT FALSE,
    card_properties JSONB,
    settings JSONB,
    raw_data JSONB,
    imported_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    FOREIGN KEY (space_id) REFERENCES "Kaiten".spaces(space_id) ON DELETE CASCADE
);

CREATE INDEX idx_boards_board_id ON "Kaiten".boards(board_id);
CREATE INDEX idx_boards_space_id ON "Kaiten".boards(space_id);
CREATE INDEX idx_boards_title ON "Kaiten".boards(title);

COMMENT ON TABLE "Kaiten".boards IS 'Доски Kaiten';


-- ============================================================
-- 3. КОЛОНКИ ДОСОК
-- ============================================================
DROP TABLE IF EXISTS "Kaiten".columns CASCADE;
CREATE TABLE "Kaiten".columns (
    id SERIAL PRIMARY KEY,
    column_id INTEGER NOT NULL UNIQUE,
    uid VARCHAR(255),
    title VARCHAR(500) NOT NULL,
    board_id INTEGER NOT NULL,
    sort_order NUMERIC(10, 4),
    col_count INTEGER,
    column_type INTEGER,
    column_id_ref INTEGER,
    external_id VARCHAR(255),
    rules INTEGER DEFAULT 0,
    pause_sla BOOLEAN DEFAULT FALSE,
    raw_data JSONB,
    imported_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    FOREIGN KEY (board_id) REFERENCES "Kaiten".boards(board_id) ON DELETE CASCADE
);

CREATE INDEX idx_columns_column_id ON "Kaiten".columns(column_id);
CREATE INDEX idx_columns_board_id ON "Kaiten".columns(board_id);

COMMENT ON TABLE "Kaiten".columns IS 'Колонки досок Kaiten';


-- ============================================================
-- 4. КАРТОЧКИ
-- ============================================================
DROP TABLE IF EXISTS "Kaiten".cards CASCADE;
CREATE TABLE "Kaiten".cards (
    id SERIAL PRIMARY KEY,
    card_id INTEGER NOT NULL UNIQUE,
    uid VARCHAR(255),
    title TEXT NOT NULL,
    board_id INTEGER NOT NULL,
    space_id INTEGER,
    column_id INTEGER,
    lane_id INTEGER,
    type_id INTEGER,
    owner_id INTEGER,
    created_at TIMESTAMP,
    updated_at TIMESTAMP,
    archived BOOLEAN DEFAULT FALSE,
    state INTEGER,
    condition INTEGER,
    asap BOOLEAN DEFAULT FALSE,
    due_date TIMESTAMP,
    description TEXT,
    comments_total INTEGER DEFAULT 0,
    comment_last_added_at TIMESTAMP,
    time_spent_sum NUMERIC(10, 2),
    size INTEGER,
    version INTEGER,
    sprint_id INTEGER,
    completed_at TIMESTAMP,
    last_moved_at TIMESTAMP,
    lane_changed_at TIMESTAMP,
    column_changed_at TIMESTAMP,
    properties JSONB,
    tag_ids INTEGER[],
    raw_data JSONB,
    imported_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    FOREIGN KEY (board_id) REFERENCES "Kaiten".boards(board_id) ON DELETE CASCADE,
    FOREIGN KEY (space_id) REFERENCES "Kaiten".spaces(space_id) ON DELETE SET NULL
);

CREATE INDEX idx_cards_card_id ON "Kaiten".cards(card_id);
CREATE INDEX idx_cards_board_id ON "Kaiten".cards(board_id);
CREATE INDEX idx_cards_space_id ON "Kaiten".cards(space_id);
CREATE INDEX idx_cards_state ON "Kaiten".cards(state);
CREATE INDEX idx_cards_owner_id ON "Kaiten".cards(owner_id);
CREATE INDEX idx_cards_archived ON "Kaiten".cards(archived);
CREATE INDEX idx_cards_created_at ON "Kaiten".cards(created_at);

COMMENT ON TABLE "Kaiten".cards IS 'Карточки Kaiten';
COMMENT ON COLUMN "Kaiten".cards.state IS '1 - To Do, 2 - In Progress, 3 - Done';


-- ============================================================
-- 5. ПОЛЬЗОВАТЕЛИ
-- ============================================================
DROP TABLE IF EXISTS "Kaiten".users CASCADE;
CREATE TABLE "Kaiten".users (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL UNIQUE,
    uid VARCHAR(255),
    full_name VARCHAR(500),
    email VARCHAR(255) NOT NULL,
    username VARCHAR(255),
    company_id INTEGER,
    created_at TIMESTAMP,
    updated_at TIMESTAMP,
    activated BOOLEAN DEFAULT TRUE,
    avatar_type INTEGER,
    avatar_initials_url TEXT,
    avatar_uploaded_url TEXT,
    initials VARCHAR(50),
    lng VARCHAR(10),
    timezone VARCHAR(50),
    theme VARCHAR(20),
    role INTEGER,
    permissions INTEGER,
    ui_version INTEGER,
    virtual BOOLEAN DEFAULT FALSE,
    external BOOLEAN DEFAULT FALSE,
    temporarily_inactive BOOLEAN DEFAULT FALSE,
    raw_data JSONB,
    imported_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_users_user_id ON "Kaiten".users(user_id);
CREATE INDEX idx_users_email ON "Kaiten".users(email);
CREATE INDEX idx_users_company_id ON "Kaiten".users(company_id);
CREATE INDEX idx_users_activated ON "Kaiten".users(activated);

COMMENT ON TABLE "Kaiten".users IS 'Пользователи Kaiten';


-- ============================================================
-- 6. ИСТОРИЯ КАРТОЧЕК
-- ============================================================
DROP TABLE IF EXISTS "Kaiten".card_history CASCADE;
CREATE TABLE "Kaiten".card_history (
    id SERIAL PRIMARY KEY,
    card_id INTEGER NOT NULL,
    changed_at TIMESTAMP,
    changed_by_id INTEGER,
    field VARCHAR(100),
    old_value TEXT,
    new_value TEXT,
    raw_data JSONB,
    imported_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    FOREIGN KEY (card_id) REFERENCES "Kaiten".cards(card_id) ON DELETE CASCADE
);

CREATE INDEX idx_card_history_card_id ON "Kaiten".card_history(card_id);
CREATE INDEX idx_card_history_changed_at ON "Kaiten".card_history(changed_at);

COMMENT ON TABLE "Kaiten".card_history IS 'История изменений карточек';


-- ============================================================
-- 7. КОММЕНТАРИИ К КАРТОЧКАМ
-- ============================================================
DROP TABLE IF EXISTS "Kaiten".card_comments CASCADE;
CREATE TABLE "Kaiten".card_comments (
    id SERIAL PRIMARY KEY,
    comment_id INTEGER NOT NULL UNIQUE,
    card_id INTEGER NOT NULL,
    author_id INTEGER,
    text TEXT,
    created_at TIMESTAMP,
    updated_at TIMESTAMP,
    raw_data JSONB,
    imported_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    FOREIGN KEY (card_id) REFERENCES "Kaiten".cards(card_id) ON DELETE CASCADE
);

CREATE INDEX idx_card_comments_card_id ON "Kaiten".card_comments(card_id);
CREATE INDEX idx_card_comments_author_id ON "Kaiten".card_comments(author_id);

COMMENT ON TABLE "Kaiten".card_comments IS 'Комментарии к карточкам';


-- ============================================================
-- 8. ЛОГИ СИНХРОНИЗАЦИИ
-- ============================================================
DROP TABLE IF EXISTS "Kaiten".sync_logs CASCADE;
CREATE TABLE "Kaiten".sync_logs (
    id SERIAL PRIMARY KEY,
    sync_type VARCHAR(50) NOT NULL,
    start_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    end_time TIMESTAMP,
    records_processed INTEGER DEFAULT 0,
    status VARCHAR(20) DEFAULT 'running',
    error_message TEXT,
    details JSONB,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_sync_logs_sync_type ON "Kaiten".sync_logs(sync_type);
CREATE INDEX idx_sync_logs_status ON "Kaiten".sync_logs(status);
CREATE INDEX idx_sync_logs_start_time ON "Kaiten".sync_logs(start_time);

COMMENT ON TABLE "Kaiten".sync_logs IS 'Логи синхронизации Kaiten';

-- ============================================================
-- 9. ИСТОРИЯ ПЕРЕМЕЩЕНИЯ УАРТОЧКИ ПО КОЛОНКАМ
-- ============================================================
CREATE TABLE IF NOT EXISTS "Kaiten".card_location_history (
    id INTEGER PRIMARY KEY,
    card_id INTEGER NOT NULL,
    board_id INTEGER,
    column_id INTEGER,
    subcolumn_id INTEGER,
    lane_id INTEGER,
    sprint_id INTEGER,
    author_id INTEGER,
    author_name TEXT,
    author_email TEXT,
    condition INTEGER,
    changed TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    _extracted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 3. Создаём индексы для производительности
CREATE INDEX IF NOT EXISTS idx_location_history_card_id 
    ON "Kaiten".card_location_history(card_id);
    
CREATE INDEX IF NOT EXISTS idx_location_history_changed 
    ON "Kaiten".card_location_history(changed);
    
CREATE INDEX IF NOT EXISTS idx_location_history_column_id 
    ON "Kaiten".card_location_history(column_id);

-- 4. Проверяем, что таблица создалась
SELECT 
    table_schema, 
    table_name, 
    table_type 
FROM information_schema.tables 
WHERE table_schema = 'Kaiten' 
    AND table_name = 'card_location_history';

-- ============================================================
-- ПРОВЕРКА СОЗДАНИЯ ТАБЛИЦ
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