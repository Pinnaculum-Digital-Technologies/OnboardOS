from __future__ import annotations

import json
from pathlib import Path
from typing import Any
from urllib.parse import urlparse
from uuid import uuid4

from app.repositories.template_repository import TemplateRepository
from app.models.template import (
    ServiceTemplate,
    TemplateReadinessIssue,
    TemplateReadinessReport,
    TemplateReadinessResponse,
    TemplateReadinessSummary,
)
from app.services.template_library import builtin_templates


class TemplateStore:
    def __init__(
        self,
        path: Path | None = None,
        *,
        repository: TemplateRepository | None = None,
    ) -> None:
        self.path = path
        self._repository = repository
        if self.path is not None:
            self.path.parent.mkdir(parents=True, exist_ok=True)
        self._ensure_seeded()

    def list_templates(self) -> list[ServiceTemplate]:
        return self._read_all()

    def get_template(self, template_id: str) -> ServiceTemplate | None:
        return next((template for template in self._read_all() if template.id == template_id), None)

    def create_template(self, payload: dict[str, Any]) -> ServiceTemplate:
        templates = self._read_all()
        payload = self._validated_payload(payload)
        template = ServiceTemplate.model_validate(
            {
                "id": payload.get("id") or str(uuid4()),
                "is_builtin": False,
                "is_editable": True,
                **payload,
            }
        )
        templates.append(template)
        self._write_all(templates)
        return template

    def update_template(self, template_id: str, payload: dict[str, Any]) -> ServiceTemplate:
        templates = self._read_all()
        for index, existing in enumerate(templates):
            if existing.id != template_id:
                continue
            if existing.is_builtin:
                raise ValueError("Built-in templates cannot be edited directly")
            payload = self._validated_payload(payload)
            updated = ServiceTemplate.model_validate(
                {
                    "id": existing.id,
                    "is_builtin": existing.is_builtin,
                    "is_editable": existing.is_editable,
                    "created_at": existing.created_at,
                    **payload,
                }
            )
            templates[index] = updated
            self._write_all(templates)
            return updated
        raise KeyError(template_id)

    def clone_template(self, template_id: str) -> ServiceTemplate:
        templates = self._read_all()
        source = next((template for template in templates if template.id == template_id), None)
        if source is None:
            raise KeyError(template_id)
        clone = ServiceTemplate.model_validate(
            {
                **source.model_dump(mode="json"),
                "id": str(uuid4()),
                "name": f"{source.name} Copy",
                "slug": f"{source.slug}-{uuid4().hex[:8]}",
                "is_builtin": False,
                "is_editable": True,
            }
        )
        templates.append(clone)
        self._write_all(templates)
        return clone

    def evaluate_template_readiness(self, template: ServiceTemplate) -> TemplateReadinessReport:
        issues: list[TemplateReadinessIssue] = []

        if not str(template.start_url).strip():
            issues.append(
                TemplateReadinessIssue(
                    severity="blocking",
                    code="missing_start_url",
                    message="Start URL is required",
                )
            )

        if not template.stages:
            issues.append(
                TemplateReadinessIssue(
                    severity="blocking",
                    code="no_stages",
                    message="No stages configured",
                )
            )

        for stage in template.stages:
            if stage.type == "click_action" and not (stage.target or "").strip():
                issues.append(
                    TemplateReadinessIssue(
                        severity="blocking",
                        code="missing_click_target",
                        message=f"{stage.title}: action label or selector is required",
                    )
                )

            if stage.type == "fill_fields":
                mappings = stage.field_mappings or {}
                if not mappings or any(not source.strip() or not destination.strip() for source, destination in mappings.items()):
                    issues.append(
                        TemplateReadinessIssue(
                            severity="blocking",
                            code="missing_fill_mapping",
                            message=f"{stage.title}: source and destination fields are required",
                        )
                    )

            if stage.type == "verify":
                if not (stage.verification_rule or "").strip():
                    issues.append(
                        TemplateReadinessIssue(
                            severity="blocking",
                            code="missing_verify_rule",
                            message=f"{stage.title}: verification rule is required",
                        )
                    )
                elif not (stage.target or "").strip():
                    issues.append(
                        TemplateReadinessIssue(
                            severity="warning",
                            code="weak_verify_target",
                            message=f"{stage.title}: verify stage has no evidence target",
                        )
                    )

            if stage.type == "approval":
                issues.append(
                    TemplateReadinessIssue(
                        severity="warning",
                        code="approval_required",
                        message=f"{stage.title}: includes a human approval stage",
                    )
                )

            if stage.type == "open_page" and not (stage.target or "").strip():
                issues.append(
                    TemplateReadinessIssue(
                        severity="warning",
                        code="weak_open_page_target",
                        message=f"{stage.title}: relies on the template start URL only",
                    )
                )

        status = "ready"
        if any(issue.severity == "blocking" for issue in issues):
            status = "blocked"
        elif issues:
            status = "warning"

        return TemplateReadinessReport(
            template_id=template.id,
            template_name=template.name,
            status=status,
            issues=issues,
        )

    def evaluate_templates_readiness(self, templates: list[ServiceTemplate]) -> TemplateReadinessResponse:
        reports = [self.evaluate_template_readiness(template) for template in templates]
        summary = TemplateReadinessSummary(
            ready=sum(report.status == "ready" for report in reports),
            warning=sum(report.status == "warning" for report in reports),
            blocked=sum(report.status == "blocked" for report in reports),
        )
        return TemplateReadinessResponse(templates=reports, summary=summary)

    def _ensure_seeded(self) -> None:
        if self._repository is not None:
            if self._repository.is_empty():
                self._write_all(builtin_templates())
            return
        assert self.path is not None
        if self.path.exists():
            return
        self._write_all(builtin_templates())

    def _read_all(self) -> list[ServiceTemplate]:
        if self._repository is not None:
            return self._repository.list_templates()
        assert self.path is not None
        if not self.path.exists():
            return []
        payload = json.loads(self.path.read_text(encoding="utf-8"))
        return [ServiceTemplate.model_validate(item) for item in payload]

    def _write_all(self, templates: list[ServiceTemplate]) -> None:
        if self._repository is not None:
            self._repository.replace_templates(templates)
            return
        assert self.path is not None
        payload = [template.model_dump(mode="json") for template in templates]
        self.path.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    def _validated_payload(self, payload: dict[str, Any]) -> dict[str, Any]:
        normalized = {
            **payload,
            "fields": [self._normalize_field(field) for field in payload.get("fields", [])],
            "stages": [self._normalize_stage(stage) for stage in payload.get("stages", [])],
        }

        field_keys = [field["key"] for field in normalized["fields"]]
        if any(not key for key in field_keys):
            raise ValueError("Template field key cannot be blank")
        if len(field_keys) != len(set(field_keys)):
            raise ValueError("Duplicate template field key")

        declared_keys = set(field_keys)
        if declared_keys:
            for stage in normalized["stages"]:
                if stage.get("type") != "fill_fields":
                    continue
                for source_key in (stage.get("field_mappings") or {}).keys():
                    if source_key not in declared_keys:
                        raise ValueError(f"Unknown template field key: {source_key}")

        for stage in normalized["stages"]:
            stage_type = stage.get("type")
            if stage_type == "click_action" and not stage.get("target"):
                raise ValueError("Action label or selector is required")
            if stage_type == "click_action" and _looks_like_url(stage.get("target")):
                raise ValueError("Click-action target cannot be a URL")

            if stage_type == "verify" and not stage.get("verification_rule"):
                raise ValueError("Verification rule is required")

            if stage_type != "fill_fields":
                continue

            mappings = stage.get("field_mappings") or {}
            if not mappings:
                raise ValueError("Source field is required")

            for source_key, destination_key in mappings.items():
                if not str(source_key).strip():
                    raise ValueError("Source field is required")
                if not str(destination_key).strip():
                    raise ValueError("Destination field is required")

        return normalized

    def _normalize_field(self, field: dict[str, Any]) -> dict[str, Any]:
        key = str(field.get("key") or "").strip()
        label = str(field.get("label") or "").strip()
        if not label:
            raise ValueError("Template field label cannot be blank")
        return {
            **field,
            "key": key,
            "label": label,
            "source_key": str(field["source_key"]).strip() if field.get("source_key") is not None else None,
            "default_value": str(field["default_value"]).strip() if field.get("default_value") is not None else None,
        }

    def _normalize_stage(self, stage: dict[str, Any]) -> dict[str, Any]:
        return {
            **stage,
            "target": str(stage["target"]).strip() if stage.get("target") is not None else None,
            "verification_rule": str(stage["verification_rule"]).strip()
            if stage.get("verification_rule") is not None
            else None,
            "field_mappings": {
                str(source_key).strip(): str(destination_key).strip()
                for source_key, destination_key in (stage.get("field_mappings") or {}).items()
            },
        }


def _looks_like_url(value: Any) -> bool:
    if value is None:
        return False
    text = str(value).strip()
    if not text:
        return False
    parsed = urlparse(text)
    return parsed.scheme in {"http", "https"} and bool(parsed.netloc)
