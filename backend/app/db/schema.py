from __future__ import annotations

SCHEMA_STATEMENTS: tuple[str, ...] = (
    """
    CREATE TABLE IF NOT EXISTS onboarding_runs (
        id TEXT PRIMARY KEY,
        status TEXT NOT NULL,
        employee_json TEXT NOT NULL,
        completion_summary_json TEXT,
        welcome_handoff_json TEXT,
        connected_services_json TEXT NOT NULL DEFAULT '[]',
        service_templates_json TEXT NOT NULL DEFAULT '[]',
        restart_of_run_id TEXT,
        archived_at TEXT,
        completed_at TEXT,
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL,
        duration_seconds REAL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS run_agents (
        id TEXT PRIMARY KEY,
        run_id TEXT NOT NULL,
        sort_order INTEGER NOT NULL,
        tool TEXT NOT NULL,
        name TEXT NOT NULL,
        icon TEXT NOT NULL,
        status TEXT NOT NULL,
        progress INTEGER NOT NULL,
        current_step TEXT,
        error TEXT,
        completed_steps_json TEXT NOT NULL DEFAULT '[]',
        duration_seconds REAL,
        updated_at TEXT NOT NULL,
        FOREIGN KEY (run_id) REFERENCES onboarding_runs(id) ON DELETE CASCADE
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS run_blockers (
        id TEXT PRIMARY KEY,
        run_id TEXT NOT NULL,
        sort_order INTEGER NOT NULL,
        agent_name TEXT NOT NULL,
        blocker_type TEXT NOT NULL,
        description TEXT NOT NULL,
        screenshot_url TEXT,
        step INTEGER NOT NULL,
        step_label TEXT NOT NULL,
        resolved INTEGER NOT NULL DEFAULT 0,
        resolution TEXT,
        created_at TEXT NOT NULL,
        FOREIGN KEY (run_id) REFERENCES onboarding_runs(id) ON DELETE CASCADE
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS audit_entries (
        id TEXT PRIMARY KEY,
        run_id TEXT NOT NULL,
        sort_order INTEGER NOT NULL,
        agent_tool TEXT,
        icon TEXT NOT NULL,
        message TEXT NOT NULL,
        level TEXT NOT NULL,
        created_at TEXT NOT NULL,
        FOREIGN KEY (run_id) REFERENCES onboarding_runs(id) ON DELETE CASCADE
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS service_templates (
        id TEXT PRIMARY KEY,
        slug TEXT NOT NULL,
        name TEXT NOT NULL,
        description TEXT,
        icon TEXT,
        start_url TEXT NOT NULL,
        is_builtin INTEGER NOT NULL,
        is_editable INTEGER NOT NULL,
        status TEXT NOT NULL,
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS service_template_fields (
        id TEXT PRIMARY KEY,
        template_id TEXT NOT NULL,
        field_key TEXT NOT NULL,
        label TEXT NOT NULL,
        source_type TEXT NOT NULL,
        source_key TEXT,
        default_value TEXT,
        sort_order INTEGER NOT NULL,
        FOREIGN KEY (template_id) REFERENCES service_templates(id) ON DELETE CASCADE
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS service_template_stages (
        id TEXT PRIMARY KEY,
        template_id TEXT NOT NULL,
        sort_order INTEGER NOT NULL,
        stage_type TEXT NOT NULL,
        title TEXT NOT NULL,
        instructions TEXT,
        target TEXT,
        requires_approval INTEGER NOT NULL DEFAULT 0,
        verification_rule TEXT,
        field_mappings_json TEXT NOT NULL DEFAULT '{}',
        FOREIGN KEY (template_id) REFERENCES service_templates(id) ON DELETE CASCADE
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS run_service_templates (
        id TEXT PRIMARY KEY,
        run_id TEXT NOT NULL,
        sort_order INTEGER NOT NULL,
        template_id TEXT NOT NULL,
        template_json TEXT NOT NULL,
        FOREIGN KEY (run_id) REFERENCES onboarding_runs(id) ON DELETE CASCADE
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS run_connected_services (
        id TEXT PRIMARY KEY,
        run_id TEXT NOT NULL,
        sort_order INTEGER NOT NULL,
        service_id TEXT NOT NULL,
        service_json TEXT NOT NULL,
        FOREIGN KEY (run_id) REFERENCES onboarding_runs(id) ON DELETE CASCADE
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS browser_profiles (
        id TEXT PRIMARY KEY,
        provider TEXT NOT NULL,
        profile_path TEXT,
        remote_profile_id TEXT,
        status TEXT NOT NULL,
        last_verified_at TEXT,
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS connected_services (
        id TEXT PRIMARY KEY,
        name TEXT NOT NULL,
        base_url TEXT NOT NULL,
        instruction_prompt TEXT NOT NULL,
        status TEXT NOT NULL,
        browser_profile_id TEXT,
        last_verified_at TEXT,
        last_error TEXT,
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL,
        FOREIGN KEY (browser_profile_id) REFERENCES browser_profiles(id) ON DELETE SET NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS connected_service_auth_sessions (
        id TEXT PRIMARY KEY,
        service_id TEXT NOT NULL,
        start_url TEXT NOT NULL,
        profile_path TEXT,
        status TEXT NOT NULL,
        last_error TEXT,
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL,
        FOREIGN KEY (service_id) REFERENCES connected_services(id) ON DELETE CASCADE
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS service_connections (
        id TEXT PRIMARY KEY,
        template_id TEXT NOT NULL,
        name TEXT NOT NULL,
        base_url TEXT NOT NULL,
        instruction_prompt TEXT NOT NULL DEFAULT '',
        status TEXT NOT NULL,
        browser_profile_id TEXT,
        last_verified_at TEXT,
        last_error TEXT,
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL,
        FOREIGN KEY (template_id) REFERENCES service_templates(id) ON DELETE CASCADE,
        FOREIGN KEY (browser_profile_id) REFERENCES browser_profiles(id) ON DELETE SET NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS connection_auth_sessions (
        id TEXT PRIMARY KEY,
        connection_id TEXT NOT NULL,
        start_url TEXT NOT NULL,
        profile_path TEXT,
        status TEXT NOT NULL,
        last_error TEXT,
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL,
        FOREIGN KEY (connection_id) REFERENCES service_connections(id) ON DELETE CASCADE
    )
    """,
)
