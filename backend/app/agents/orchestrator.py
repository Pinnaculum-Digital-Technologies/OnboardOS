from __future__ import annotations

import time
import threading
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor, as_completed

from app.agents.github_agent import run_github_agent
from app.agents.gsuite_agent import run_gsuite_agent
from app.agents.connected_service_runner import run_connected_service
from app.agents.nova_runtime import should_use_real_agent
from app.agents.slack_agent import run_slack_agent
from app.agents.template_runner import run_template_service
from app.models.employee import EmployeeCreate, Role, ToolId
from app.core.state import run_store
from app.services.audit import log_event
from app.services.completion import finalize_run_completion


ROLE_DEFAULTS: dict[Role, list[ToolId]] = {
    "software_engineer": ["gsuite", "slack", "github"],
    "designer": ["gsuite", "slack"],
    "sales": ["gsuite", "slack"],
    "manager": ["gsuite", "slack", "github"],
}

AGENT_MAP: dict[ToolId, Callable[[str, EmployeeCreate], dict]] = {
    "gsuite": run_gsuite_agent,
    "slack": run_slack_agent,
    "github": run_github_agent,
}


def resolve_tool_list(role: Role, requested: list[ToolId]) -> list[ToolId]:
    if requested:
        return [tool for tool in dict.fromkeys(requested) if tool in AGENT_MAP]
    defaults = ROLE_DEFAULTS[role]
    return [tool for tool in defaults if tool in AGENT_MAP]


def _execute_tools_in_parallel(run_id: str, employee: EmployeeCreate, tools: list[ToolId]) -> list[dict]:
    results: list[dict] = []
    with ThreadPoolExecutor(max_workers=max(1, len(tools))) as pool:
        futures = {pool.submit(AGENT_MAP[tool], run_id, employee): tool for tool in tools}
        for future in as_completed(futures):
            tool = futures[future]
            try:
                results.append(future.result())
            except Exception as exc:
                log_event(run_id, "❌", f"{tool} raised an unhandled exception: {exc}", "error", tool)
                results.append({"success": False, "tool": tool, "error": str(exc)})
    return results


def _execute_tools_serially(run_id: str, employee: EmployeeCreate, tools: list[ToolId]) -> list[dict]:
    results: list[dict] = []
    for tool in tools:
        try:
            results.append(AGENT_MAP[tool](run_id, employee))
        except Exception as exc:
            log_event(run_id, "❌", f"{tool} raised an unhandled exception: {exc}", "error", tool)
            results.append({"success": False, "tool": tool, "error": str(exc)})
    return results


def _persist_completion_artifacts(run_id: str) -> None:
    current_run = run_store.get(run_id)
    if current_run is None:
        return
    summary, handoff = finalize_run_completion(current_run)
    run_store.set_completion_artifacts(run_id, completion_summary=summary, welcome_handoff=handoff)


def start_onboarding_run(run_id: str, employee: EmployeeCreate, tools: list[str]) -> None:
    started = time.time()
    run_store.set_status(run_id, "running")
    log_event(run_id, "🚀", f"Started onboarding for {employee.full_name}")
    log_event(run_id, "🧠", f"Selected tools: {', '.join(tools)}")

    current_run = run_store.get(run_id)
    if current_run is not None and current_run.connected_services and all(
        service.browser_profile_id is not None for service in current_run.connected_services
    ):
        results = [run_connected_service(run_id, employee, connected_service) for connected_service in current_run.connected_services]
        success_count = sum(1 for result in results if result.get("success"))
        total = len(results)
        elapsed = round(time.time() - started, 1)

        if success_count == total:
            run_store.set_status(run_id, "complete", duration_seconds=elapsed)
            log_event(run_id, "✅", f"All {total} tools provisioned in {elapsed}s", "success")
        elif success_count > 0:
            run_store.set_status(run_id, "complete_with_errors", duration_seconds=elapsed)
            log_event(run_id, "⚠", f"{success_count}/{total} tools completed successfully", "warn")
        else:
            run_store.set_status(run_id, "failed", duration_seconds=elapsed)
            log_event(run_id, "❌", "All provisioning agents failed", "error")

        _persist_completion_artifacts(run_id)
        return

    if current_run is not None and current_run.service_templates:
        results = [run_template_service(run_id, employee, service_template) for service_template in current_run.service_templates]
        success_count = sum(1 for result in results if result.get("success"))
        total = len(results)
        elapsed = round(time.time() - started, 1)

        if success_count == total:
            run_store.set_status(run_id, "complete", duration_seconds=elapsed)
            log_event(run_id, "✅", f"All {total} tools provisioned in {elapsed}s", "success")
        elif success_count > 0:
            run_store.set_status(run_id, "complete_with_errors", duration_seconds=elapsed)
            log_event(run_id, "⚠", f"{success_count}/{total} tools completed successfully", "warn")
        else:
            run_store.set_status(run_id, "failed", duration_seconds=elapsed)
            log_event(run_id, "❌", "All provisioning agents failed", "error")

        _persist_completion_artifacts(run_id)
        return

    live_mode = any(should_use_real_agent(tool) for tool in tools)
    if live_mode:
        log_event(run_id, "🧭", "Using guided live-agent execution so browser work stays in one visible lane")
        results = _execute_tools_serially(run_id, employee, tools)
    else:
        results = _execute_tools_in_parallel(run_id, employee, tools)

    success_count = sum(1 for result in results if result.get("success"))
    total = len(tools)
    elapsed = round(time.time() - started, 1)

    if success_count == total:
        run_store.set_status(run_id, "complete", duration_seconds=elapsed)
        log_event(run_id, "✅", f"All {total} tools provisioned in {elapsed}s", "success")
    elif success_count > 0:
        run_store.set_status(run_id, "complete_with_errors", duration_seconds=elapsed)
        log_event(run_id, "⚠", f"{success_count}/{total} tools completed successfully", "warn")
    else:
        run_store.set_status(run_id, "failed", duration_seconds=elapsed)
        log_event(run_id, "❌", "All provisioning agents failed", "error")

    _persist_completion_artifacts(run_id)


def launch_onboarding_run(run_id: str, employee: EmployeeCreate, tools: list[str]) -> threading.Thread:
    thread = threading.Thread(
        target=start_onboarding_run,
        args=(run_id, employee, tools),
        name=f"onboarding-run-{run_id}",
        daemon=True,
    )
    thread.start()
    return thread
