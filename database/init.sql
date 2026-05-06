-- ============================================================
-- Facial Attendance System — Database Schema
-- PostgreSQL 16 + pgvector
-- ============================================================

-- Enable required extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "vector";
CREATE EXTENSION IF NOT EXISTS "pg_trgm";  -- for fuzzy text search

-- ─── ENUM types ──────────────────────────────────────────────────────────────

CREATE TYPE attendance_type AS ENUM ('entry', 'exit');
CREATE TYPE employee_status AS ENUM ('active', 'inactive', 'suspended');
CREATE TYPE user_role AS ENUM ('superadmin', 'admin', 'manager', 'viewer');
CREATE TYPE camera_status AS ENUM ('active', 'inactive', 'error');

-- ─── companies ───────────────────────────────────────────────────────────────

CREATE TABLE companies (
    id          UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name        VARCHAR(255) NOT NULL,
    cnpj        VARCHAR(18) UNIQUE,
    email       VARCHAR(255),
    phone       VARCHAR(30),
    address     TEXT,
    logo_url    TEXT,
    is_active   BOOLEAN NOT NULL DEFAULT TRUE,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_companies_cnpj ON companies (cnpj);
CREATE INDEX idx_companies_active ON companies (is_active);

-- ─── users (admins / managers) ───────────────────────────────────────────────

CREATE TABLE users (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    company_id      UUID NOT NULL REFERENCES companies(id) ON DELETE CASCADE,
    name            VARCHAR(255) NOT NULL,
    email           VARCHAR(255) NOT NULL UNIQUE,
    hashed_password TEXT NOT NULL,
    role            user_role NOT NULL DEFAULT 'viewer',
    is_active       BOOLEAN NOT NULL DEFAULT TRUE,
    last_login      TIMESTAMPTZ,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_users_email ON users (email);
CREATE INDEX idx_users_company ON users (company_id);

-- ─── employees ───────────────────────────────────────────────────────────────

CREATE TABLE employees (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    company_id      UUID NOT NULL REFERENCES companies(id) ON DELETE CASCADE,
    name            VARCHAR(255) NOT NULL,
    email           VARCHAR(255),
    badge_number    VARCHAR(50),
    department      VARCHAR(100),
    position        VARCHAR(100),
    work_schedule   JSONB DEFAULT '{"start": "09:00", "end": "18:00", "days": [1,2,3,4,5]}',
    status          employee_status NOT NULL DEFAULT 'active',
    photo_url       TEXT,           -- primary profile photo path
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (company_id, badge_number),
    UNIQUE (company_id, email)
);

CREATE INDEX idx_employees_company ON employees (company_id);
CREATE INDEX idx_employees_status ON employees (status);
CREATE INDEX idx_employees_name_trgm ON employees USING gin (name gin_trgm_ops);

-- ─── face_embeddings ─────────────────────────────────────────────────────────
-- Stores 512-dimensional InsightFace (ArcFace) embeddings

CREATE TABLE face_embeddings (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    employee_id     UUID NOT NULL REFERENCES employees(id) ON DELETE CASCADE,
    company_id      UUID NOT NULL REFERENCES companies(id) ON DELETE CASCADE,
    embedding       VECTOR(512) NOT NULL,   -- ArcFace buffalo_l = 512 dims
    source_image    TEXT,                   -- original filename for audit
    quality_score   FLOAT,                  -- face detection quality 0–1
    is_active       BOOLEAN NOT NULL DEFAULT TRUE,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- IVFFlat index for fast approximate nearest-neighbor search
-- lists = sqrt(num_rows) is a good starting point
CREATE INDEX idx_face_embeddings_employee ON face_embeddings (employee_id);
CREATE INDEX idx_face_embeddings_company ON face_embeddings (company_id);
CREATE INDEX idx_face_embeddings_active ON face_embeddings (is_active) WHERE is_active = TRUE;
CREATE INDEX idx_face_embeddings_vector
    ON face_embeddings USING ivfflat (embedding vector_cosine_ops)
    WITH (lists = 100);

-- ─── cameras ─────────────────────────────────────────────────────────────────

CREATE TABLE cameras (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    company_id      UUID NOT NULL REFERENCES companies(id) ON DELETE CASCADE,
    name            VARCHAR(255) NOT NULL,
    location        VARCHAR(255),
    stream_url      TEXT,       -- RTSP or HTTP stream URL; NULL = use webcam
    status          camera_status NOT NULL DEFAULT 'active',
    config          JSONB DEFAULT '{}',   -- future: resolution, fps, etc.
    last_seen       TIMESTAMPTZ,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_cameras_company ON cameras (company_id);

-- ─── attendance_logs ─────────────────────────────────────────────────────────

CREATE TABLE attendance_logs (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    employee_id     UUID NOT NULL REFERENCES employees(id) ON DELETE CASCADE,
    company_id      UUID NOT NULL REFERENCES companies(id) ON DELETE CASCADE,
    camera_id       UUID REFERENCES cameras(id) ON DELETE SET NULL,
    type            attendance_type NOT NULL,
    confidence      FLOAT NOT NULL,        -- similarity score 0–1
    snapshot_url    TEXT,                  -- frame at time of recognition
    is_manual       BOOLEAN NOT NULL DEFAULT FALSE,  -- manual override
    notes           TEXT,
    logged_at       TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_attendance_employee ON attendance_logs (employee_id);
CREATE INDEX idx_attendance_company ON attendance_logs (company_id);
CREATE INDEX idx_attendance_logged_at ON attendance_logs (logged_at DESC);
CREATE INDEX idx_attendance_date ON attendance_logs (company_id, logged_at);

-- Partial index to quickly find today's records
CREATE INDEX idx_attendance_today
    ON attendance_logs (company_id, employee_id, logged_at)
    WHERE logged_at >= CURRENT_DATE;

-- ─── audit_logs ──────────────────────────────────────────────────────────────

CREATE TABLE audit_logs (
    id          UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id     UUID REFERENCES users(id) ON DELETE SET NULL,
    company_id  UUID REFERENCES companies(id) ON DELETE CASCADE,
    action      VARCHAR(100) NOT NULL,
    resource    VARCHAR(100),
    resource_id UUID,
    old_data    JSONB,
    new_data    JSONB,
    ip_address  INET,
    user_agent  TEXT,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_audit_company ON audit_logs (company_id, created_at DESC);
CREATE INDEX idx_audit_user ON audit_logs (user_id);

-- ─── updated_at trigger ──────────────────────────────────────────────────────

CREATE OR REPLACE FUNCTION set_updated_at()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_companies_updated_at
    BEFORE UPDATE ON companies
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();

CREATE TRIGGER trg_users_updated_at
    BEFORE UPDATE ON users
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();

CREATE TRIGGER trg_employees_updated_at
    BEFORE UPDATE ON employees
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();

CREATE TRIGGER trg_cameras_updated_at
    BEFORE UPDATE ON cameras
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();

-- ─── Seed: default superadmin company + user ─────────────────────────────────
-- Password: Admin@123  (bcrypt hash — CHANGE IN PRODUCTION)

INSERT INTO companies (id, name, email)
VALUES ('00000000-0000-0000-0000-000000000001', 'Empresa Demonstração', 'demo@empresa.com');

INSERT INTO users (company_id, name, email, hashed_password, role)
VALUES (
    '00000000-0000-0000-0000-000000000001',
    'Administrador',
    'admin@empresa.com',
    '$2b$12$EixZaYVK1fsbw1ZfbX3OXePaWxn96p36WQoeG6Lruj3vjPGga31lW',
    'admin'
);
