from __future__ import annotations

from app.db.sqlite import SQLiteDatabase
from app.models.template import ServiceTemplate, TemplateField, TemplateStage


class TemplateRepository:
    def __init__(self, database: SQLiteDatabase) -> None:
        self.database = database
        self.database.initialize()

    def list_templates(self) -> list[ServiceTemplate]:
        with self.database.connect() as connection:
            template_rows = connection.execute(
                "SELECT * FROM service_templates ORDER BY is_builtin DESC, created_at ASC"
            ).fetchall()

            templates: list[ServiceTemplate] = []
            for row in template_rows:
                fields = [
                    TemplateField.model_validate(
                        {
                            "key": field_row["field_key"],
                            "label": field_row["label"],
                            "source_type": field_row["source_type"],
                            "source_key": field_row["source_key"],
                            "default_value": field_row["default_value"],
                        }
                    )
                    for field_row in connection.execute(
                        """
                        SELECT *
                        FROM service_template_fields
                        WHERE template_id = ?
                        ORDER BY sort_order ASC
                        """,
                        (row["id"],),
                    ).fetchall()
                ]

                stages = [
                    TemplateStage.model_validate(
                        {
                            "order": stage_row["sort_order"],
                            "type": stage_row["stage_type"],
                            "title": stage_row["title"],
                            "instructions": stage_row["instructions"],
                            "target": stage_row["target"],
                            "requires_approval": bool(stage_row["requires_approval"]),
                            "verification_rule": stage_row["verification_rule"],
                            "field_mappings": self._load_json(stage_row["field_mappings_json"]) or {},
                        }
                    )
                    for stage_row in connection.execute(
                        """
                        SELECT *
                        FROM service_template_stages
                        WHERE template_id = ?
                        ORDER BY sort_order ASC
                        """,
                        (row["id"],),
                    ).fetchall()
                ]

                templates.append(
                    ServiceTemplate.model_validate(
                        {
                            "id": row["id"],
                            "name": row["name"],
                            "slug": row["slug"],
                            "description": row["description"],
                            "icon": row["icon"],
                            "start_url": row["start_url"],
                            "is_builtin": bool(row["is_builtin"]),
                            "is_editable": bool(row["is_editable"]),
                            "status": row["status"],
                            "created_at": row["created_at"],
                            "updated_at": row["updated_at"],
                            "fields": fields,
                            "stages": stages,
                        }
                    )
                )
        return templates

    def replace_templates(self, templates: list[ServiceTemplate]) -> None:
        with self.database.connect() as connection:
            connection.execute("DELETE FROM service_template_fields")
            connection.execute("DELETE FROM service_template_stages")
            connection.execute("DELETE FROM service_templates")

            connection.executemany(
                """
                INSERT INTO service_templates (
                    id,
                    slug,
                    name,
                    description,
                    icon,
                    start_url,
                    is_builtin,
                    is_editable,
                    status,
                    created_at,
                    updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                [
                    (
                        template.id,
                        template.slug,
                        template.name,
                        template.description,
                        template.icon,
                        template.start_url,
                        int(template.is_builtin),
                        int(template.is_editable),
                        template.status,
                        template.created_at.isoformat(),
                        template.updated_at.isoformat(),
                    )
                    for template in templates
                ],
            )

            connection.executemany(
                """
                INSERT INTO service_template_fields (
                    id,
                    template_id,
                    field_key,
                    label,
                    source_type,
                    source_key,
                    default_value,
                    sort_order
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                [
                    (
                        f"{template.id}:field:{index}",
                        template.id,
                        field.key,
                        field.label,
                        field.source_type,
                        field.source_key,
                        field.default_value,
                        index,
                    )
                    for template in templates
                    for index, field in enumerate(template.fields, start=1)
                ],
            )

            connection.executemany(
                """
                INSERT INTO service_template_stages (
                    id,
                    template_id,
                    sort_order,
                    stage_type,
                    title,
                    instructions,
                    target,
                    requires_approval,
                    verification_rule,
                    field_mappings_json
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                [
                    (
                        f"{template.id}:stage:{index}",
                        template.id,
                        stage.order,
                        stage.type,
                        stage.title,
                        stage.instructions,
                        stage.target,
                        int(stage.requires_approval),
                        stage.verification_rule,
                        self._dump_json(stage.field_mappings),
                    )
                    for template in templates
                    for index, stage in enumerate(template.stages, start=1)
                ],
            )
            connection.commit()

    def is_empty(self) -> bool:
        with self.database.connect() as connection:
            row = connection.execute("SELECT COUNT(*) AS count FROM service_templates").fetchone()
        return row is not None and int(row["count"]) == 0

    @staticmethod
    def _dump_json(value: dict[str, str]) -> str:
        from json import dumps

        return dumps(value)

    @staticmethod
    def _load_json(value: str | None):
        from json import loads

        if value is None:
            return None
        return loads(value)
