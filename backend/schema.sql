-- Initialize the database
CREATE DATABASE IF NOT EXISTS nocode_engine;
USE nocode_engine;

-- ---------------------------------------------------------
-- 1. USERS TABLE
-- ---------------------------------------------------------
CREATE TABLE IF NOT EXISTS users (
    id VARCHAR(36) PRIMARY KEY,
    username VARCHAR(255) NOT NULL UNIQUE,
    email VARCHAR(255) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    role VARCHAR(50) DEFAULT 'user',        -- 'user' or 'admin'
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- ---------------------------------------------------------
-- 2. PROJECTS TABLE
-- ---------------------------------------------------------
CREATE TABLE IF NOT EXISTS projects (
    id VARCHAR(36) PRIMARY KEY,
    user_id VARCHAR(36) NOT NULL,
    name VARCHAR(255) NOT NULL,
    description TEXT,
    framework_language VARCHAR(50) NOT NULL,  -- e.g., 'python'
    framework_choice VARCHAR(50) NOT NULL,    -- e.g., 'flask'
    code_base_dir VARCHAR(500),               -- Path where final code is saved
    conf_file_path VARCHAR(500),              -- Path for security/global configs
    status VARCHAR(50) DEFAULT 'draft',       -- 'draft', 'generating', 'completed', 'failed'
    environment_vars JSON,                    -- Global project env vars (e.g., secret keys)
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    last_modified_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

-- ---------------------------------------------------------
-- 3. DEFAULT MODULES REGISTRY
-- ---------------------------------------------------------
-- Note: This table is pre-populated by you (the admin) so the engine knows what it can build.
CREATE TABLE IF NOT EXISTS default_modules (
    id VARCHAR(36) PRIMARY KEY,
    framework_language VARCHAR(50) NOT NULL,
    framework_choice VARCHAR(50) NOT NULL,
    module_name VARCHAR(100) NOT NULL,        -- e.g., 'mysql_db', 'jwt_auth'
    category VARCHAR(50) NOT NULL,            -- e.g., 'database', 'auth', 'api'
    description TEXT,
    version VARCHAR(20) DEFAULT '1.0.0',
    stub_file_path VARCHAR(500) NOT NULL,     -- Where the actual .stub file lives on your OS
    default_config JSON,                      -- The default schema for the UI double-click panel
    dependencies JSON,                        -- Array of required modules (e.g., ["mysql_db"])
    UNIQUE KEY unique_module (framework_language, framework_choice, module_name)
);

-- ---------------------------------------------------------
-- 4. ARCHITECTURES TABLE (The Canvas State)
-- ---------------------------------------------------------
-- This is where the React frontend constantly saves the user's progress.
CREATE TABLE IF NOT EXISTS architectures (
    id VARCHAR(36) PRIMARY KEY,
    project_id VARCHAR(36) NOT NULL,
    nodes_data JSON,                          -- The dragged modules + user's custom configs
    edges_data JSON,                          -- How the modules connect to each other
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE
);

-- ---------------------------------------------------------
-- 5. GENERATION LOGS TABLE
-- ---------------------------------------------------------
-- Tracks the engine's success/failures so you can debug without guessing.
CREATE TABLE IF NOT EXISTS generation_logs (
    id VARCHAR(36) PRIMARY KEY,
    project_id VARCHAR(36) NOT NULL,
    status VARCHAR(50) NOT NULL,              -- 'generating', 'success', 'failed'
    error_message TEXT,                       -- Captures exact Python traceback if it crashes
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE
);
