-- Создаём материализованное представление для дашборда
DROP MATERIALIZED VIEW IF EXISTS kaiten.dashboard_data_mv;

CREATE MATERIALIZED VIEW kaiten.dashboard_data_mv AS
SELECT 
    c.card_id,
    c.title,
    c.board_id,
    b.name as board_name,
    c.column_id,
    col.name as column_name,
    c.task_type,
    c.is_closed,
    c.created_at,
    c.updated_at,
    c.assignee_id,
    u.name as assignee_name,
    c.space_id,
    s.name as space_name,
    clh.moved_at,
    clh.from_column_id,
    clh.to_column_id,
    DATE_TRUNC('week', clh.moved_at) as week,
    EXTRACT(EPOCH FROM (LEAD(clh.moved_at) OVER (
        PARTITION BY c.card_id 
        ORDER BY clh.moved_at
    ) - clh.moved_at)) / 3600 as hours_in_column
FROM kaiten.cards c
LEFT JOIN kaiten.boards b ON c.board_id = b.board_id
LEFT JOIN kaiten.columns col ON c.column_id = col.column_id
LEFT JOIN kaiten.users u ON c.assignee_id = u.user_id
LEFT JOIN kaiten.spaces s ON c.space_id = s.space_id
LEFT JOIN kaiten.card_location_history clh ON c.card_id = clh.card_id
WHERE c.task_type IS NOT NULL
WITH NO DATA;

-- Создаём индексы
CREATE INDEX IF NOT EXISTS idx_dashboard_board_name ON kaiten.dashboard_data_mv(board_name);
CREATE INDEX IF NOT EXISTS idx_dashboard_task_type ON kaiten.dashboard_data_mv(task_type);
CREATE INDEX IF NOT EXISTS idx_dashboard_is_closed ON kaiten.dashboard_data_mv(is_closed);
CREATE INDEX IF NOT EXISTS idx_dashboard_week ON kaiten.dashboard_data_mv(week);

-- Заполняем данными
REFRESH MATERIALIZED VIEW kaiten.dashboard_data_mv;

-- Проверяем
SELECT COUNT(*) as total_records FROM kaiten.dashboard_data_mv;
