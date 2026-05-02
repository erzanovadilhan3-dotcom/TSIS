-- ============================================================
-- phonebook schema (FIXED VERSION for name-based system)
-- ============================================================

-- =========================
-- 1. GROUPS TABLE
-- =========================
CREATE TABLE IF NOT EXISTS groups (
    id   SERIAL PRIMARY KEY,
    name VARCHAR(50) UNIQUE NOT NULL
);

-- default groups
INSERT INTO groups (name) VALUES
    ('Family'), ('Work'), ('Friend'), ('Other')
ON CONFLICT (name) DO NOTHING;


-- =========================
-- 2. CONTACTS TABLE (FIXED)
-- =========================
CREATE TABLE IF NOT EXISTS contacts (
    id       SERIAL PRIMARY KEY,
    name     VARCHAR(100) NOT NULL,   -- 👈 ВМЕСТО first_name + last_name
    email    VARCHAR(100),
    birthday DATE,
    group_id INTEGER REFERENCES groups(id)
);

-- если таблица уже была старая → просто добавляем name
DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM information_schema.columns
        WHERE table_name='contacts' AND column_name='name'
    ) THEN
        ALTER TABLE contacts ADD COLUMN name VARCHAR(100);
    END IF;
END
$$;


-- =========================
-- 3. PHONES TABLE
-- =========================
CREATE TABLE IF NOT EXISTS phones (
    id         SERIAL PRIMARY KEY,
    contact_id INTEGER NOT NULL REFERENCES contacts(id) ON DELETE CASCADE,
    phone      VARCHAR(20) NOT NULL,
    type       VARCHAR(10) CHECK (type IN ('home', 'work', 'mobile'))
);