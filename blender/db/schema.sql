-- db/schema.sql — DarianVille SQLite schema

CREATE TABLE IF NOT EXISTS materials (
    name        TEXT PRIMARY KEY,
    base_r      REAL DEFAULT 0.8,
    base_g      REAL DEFAULT 0.8,
    base_b      REAL DEFAULT 0.8,
    roughness   REAL DEFAULT 0.8,
    metallic    REAL DEFAULT 0.0,
    specular    REAL DEFAULT 0.1,
    transmission REAL DEFAULT 0.0,
    alpha       REAL DEFAULT 1.0
);

CREATE TABLE IF NOT EXISTS objects (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    name        TEXT UNIQUE NOT NULL,
    mesh        TEXT NOT NULL DEFAULT 'cube',   -- cube | cylinder | sphere | torus
    pos_x       REAL DEFAULT 0.0,
    pos_y       REAL DEFAULT 0.0,
    pos_z       REAL DEFAULT 0.0,
    rot_x       REAL DEFAULT 0.0,
    rot_y       REAL DEFAULT 0.0,
    rot_z       REAL DEFAULT 0.0,
    scale_x     REAL DEFAULT 1.0,
    scale_y     REAL DEFAULT 1.0,
    scale_z     REAL DEFAULT 1.0,
    material    TEXT REFERENCES materials(name),
    visible     INTEGER DEFAULT 1,
    metadata    TEXT DEFAULT '{}'            -- JSON blob for extra properties
);

CREATE TABLE IF NOT EXISTS scene_config (
    key         TEXT PRIMARY KEY,
    value       TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS rebuild_log (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    triggered_at    REAL NOT NULL,
    completed_at    REAL,
    status          TEXT DEFAULT 'pending',  -- pending | success | error
    message         TEXT
);
