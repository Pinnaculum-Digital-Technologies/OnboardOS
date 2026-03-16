from fastapi import APIRouter, HTTPException, Response

from app.agents.orchestrator import launch_onboarding_run, resolve_tool_list
from app.api import templates as templates_api
from app.core.state import run_store
from app.models.employee import EmployeeCreate
from app.models.run import OnboardingRun, RunConnectedService
from app.services import runtime_config
from app.services.connected_service_manager import build_connected_service_manager
from app.services.service_connection_manager import build_connection_manager


router = APIRouter(tags=["onboarding"])


@router.post("/onboard", response_model=OnboardingRun, status_code=201)
async def create_run(employee: EmployeeCreate) -> OnboardingRun:
    connected_services: list[RunConnectedService] = []
    service_templates = []
    employee_for_run = employee
    selected_template_ids = employee.service_template_ids

    resolved_connected_services = _resolve_ready_connected_services(employee.connected_service_ids)
    if resolved_connected_services is not None:
        connected_services = [_snapshot_connected_service(service) for service in resolved_connected_services]
        tools = [service.id for service in resolved_connected_services]
        readiness_issues = _connected_service_runtime_preflight()
    else:
        if employee.connected_service_ids and not selected_template_ids:
            selected_template_ids = _template_ids_for_connections(employee.connected_service_ids)
            employee_for_run = employee.model_copy(update={"service_template_ids": selected_template_ids})

        if selected_template_ids:
            templates_by_id = {template.id: template for template in templates_api.template_store.list_templates()}
            missing_ids = [template_id for template_id in selected_template_ids if template_id not in templates_by_id]
            if missing_ids:
                raise HTTPException(status_code=422, detail=f"Unknown service template: {missing_ids[0]}")
            service_templates = [templates_by_id[template_id] for template_id in selected_template_ids]
            readiness = templates_api.template_store.evaluate_templates_readiness(service_templates)
            blocked_reports = [report for report in readiness.templates if report.status == "blocked"]
            if blocked_reports:
                detail = " ; ".join(
                    f"{report.template_name} not ready: {report.issues[0].message}"
                    for report in blocked_reports
                )
                raise HTTPException(status_code=422, detail=detail)
            _validate_service_connections(employee_for_run, service_templates)
            tools = [template.slug for template in service_templates]
            readiness_issues = _template_runtime_preflight(service_templates)
            connected_services = _snapshot_template_backed_services(employee_for_run, service_templates)
        else:
            tools = resolve_tool_list(employee.role, employee.tools_requested)
            readiness_issues = runtime_config.validate_tools_live_ready(tools)
    if readiness_issues:
        raise HTTPException(status_code=422, detail=" ; ".join(readiness_issues))
    run = run_store.create(
        employee_for_run,
        tools,
        connected_services=connected_services,
        service_templates=service_templates,
    )
    launch_onboarding_run(run.id, employee_for_run, tools)
    return run


@router.get("/runs", response_model=list[OnboardingRun])
async def list_runs() -> list[OnboardingRun]:
    return run_store.list_all()


@router.get("/runs/{run_id}", response_model=OnboardingRun)
async def get_run(run_id: str) -> OnboardingRun:
    run = run_store.get(run_id)
    if run is None:
        raise HTTPException(status_code=404, detail="Run not found")
    return run


@router.get("/runs/{run_id}/log")
async def get_run_log(run_id: str) -> dict:
    run = run_store.get(run_id)
    if run is None:
        raise HTTPException(status_code=404, detail="Run not found")
    return {"run_id": run_id, "entries": [entry.model_dump(mode="json") for entry in run.audit_log]}


@router.post("/runs/{run_id}/archive", status_code=204)
async def archive_run(run_id: str) -> Response:
    run = run_store.get(run_id)
    if run is None:
        raise HTTPException(status_code=404, detail="Run not found")

    try:
        run_store.archive(run_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    return Response(status_code=204)


@router.post("/runs/{run_id}/restart", response_model=OnboardingRun)
async def restart_run(run_id: str) -> OnboardingRun:
    run = run_store.get(run_id)
    if run is None:
        raise HTTPException(status_code=404, detail="Run not found")

    try:
        restarted = run_store.restart(run_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    tools = [agent.tool for agent in restarted.agents]
    launch_onboarding_run(restarted.id, restarted.employee, tools)
    return restarted


def _template_runtime_preflight(service_templates: list) -> list[str]:
    issues: list[str] = []
    built_in_tools = [template.slug for template in service_templates if template.slug in runtime_config.TOOL_LABELS]

    if built_in_tools:
        issues.extend(runtime_config.validate_tools_live_ready(built_in_tools))

    if not runtime_config.NOVA_ACT_AVAILABLE:
        issues.append("nova-act is not installed in the backend environment.")
    elif not runtime_config.has_nova_act_credentials():
        issues.append("NOVA_ACT_API_KEY is not configured for the backend.")

    return issues


def _connected_service_runtime_preflight() -> list[str]:
    issues: list[str] = []
    if not runtime_config.NOVA_ACT_AVAILABLE:
        issues.append("nova-act is not installed in the backend environment.")
    elif not runtime_config.has_nova_act_credentials():
        issues.append("NOVA_ACT_API_KEY is not configured for the backend.")
    return issues


def _resolve_ready_connected_services(connection_ids: list[str]):
    if not connection_ids:
        return None

    manager = build_connected_service_manager()
    resolved = [manager.get_service(connection_id) for connection_id in connection_ids]
    if all(service is None for service in resolved):
        return None

    services = []
    for connection_id, service in zip(connection_ids, resolved, strict=True):
        if service is None:
            raise HTTPException(status_code=422, detail=f"Unknown connected service: {connection_id}")
        if service.status != "ready":
            raise HTTPException(status_code=422, detail="A ready connected service is required for launch")
        services.append(service)
    return services


def _snapshot_connected_service(service) -> RunConnectedService:
    return RunConnectedService.model_validate(service.model_dump(mode="json"))


def _snapshot_template_backed_services(employee: EmployeeCreate, service_templates: list) -> list[RunConnectedService]:
    if not employee.connected_service_ids:
        return [
            RunConnectedService(
                id=template.id,
                name=template.name,
                slug=template.slug,
                icon=template.icon,
                base_url=template.start_url,
            )
            for template in service_templates
        ]

    connection_manager = build_connection_manager()
    snapshots: list[RunConnectedService] = []
    for template_id, connection_id in zip(employee.service_template_ids, employee.connected_service_ids, strict=True):
        template = next(template for template in service_templates if template.id == template_id)
        connection = connection_manager.get_connection(connection_id)
        if connection is None:
            continue
        snapshots.append(
            RunConnectedService(
                id=connection.id,
                name=connection.name,
                slug=template.slug,
                icon=template.icon,
                base_url=connection.base_url,
                instruction_prompt=connection.instruction_prompt,
                status=connection.status,
                browser_profile_id=connection.browser_profile_id,
                last_verified_at=connection.last_verified_at,
                created_at=connection.created_at,
                updated_at=connection.updated_at,
            )
        )
    return snapshots


def _validate_service_connections(employee: EmployeeCreate, service_templates: list) -> None:
    if len(employee.connected_service_ids) != len(employee.service_template_ids):
        raise HTTPException(status_code=422, detail="A ready service connection is required for each selected service template")

    connection_manager = build_connection_manager()
    for template_id, connection_id in zip(employee.service_template_ids, employee.connected_service_ids, strict=True):
        connection = connection_manager.get_connection(connection_id)
        if connection is None:
            raise HTTPException(status_code=422, detail=f"Unknown service connection: {connection_id}")
        if connection.template_id != template_id:
            raise HTTPException(status_code=422, detail="Selected service connection does not match the chosen template")
        if connection.status != "ready":
            raise HTTPException(status_code=422, detail="A ready service connection is required for each selected service template")


def _template_ids_for_connections(connection_ids: list[str]) -> list[str]:
    connection_manager = build_connection_manager()
    template_ids: list[str] = []

    for connection_id in connection_ids:
        connection = connection_manager.get_connection(connection_id)
        if connection is None:
            raise HTTPException(status_code=422, detail=f"Unknown service connection: {connection_id}")
        template_ids.append(connection.template_id)

    return template_ids
