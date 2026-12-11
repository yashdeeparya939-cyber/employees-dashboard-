ALTER TABLE org_units ADD COLUMN manager_user_id INTEGER REFERENCES users(id) ON DELETE SET NULL;

CREATE INDEX IF NOT EXISTS idx_units_manager ON org_units(manager_user_id);
