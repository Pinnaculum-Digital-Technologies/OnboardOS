from app.core.config import settings
from app.models.employee import EmployeeCreate
from app.models.run import HandoffStatus, WelcomeHandoff


def generate_welcome_script(employee: EmployeeCreate) -> str:
    first_name = employee.full_name.split()[0]
    return (
        f"Hi {first_name}, welcome to the team. "
        f"Your accounts are ready and your manager {employee.manager_name} will contact you shortly. "
        f"We're excited to have you start on {employee.start_date}."
    )


def determine_handoff_status(employee: EmployeeCreate, script: str) -> HandoffStatus:
    if not settings.is_production:
        print(
            "[VOICE MOCK] Handoff queued",
            {"email": employee.email, "phone_number": employee.phone_number, "script": script},
        )
        return "mocked"
    
    print(
        "[VOICE] TODO: hand off welcome script to Amazon Connect",
        {"email": employee.email, "phone_number": employee.phone_number, "script": script},
    )
    return "queued"


def send_welcome_voice_handoff(employee: EmployeeCreate) -> WelcomeHandoff:
    script = generate_welcome_script(employee)
    status = determine_handoff_status(employee, script)
    return WelcomeHandoff(
        status=status,
        reason=None,
        message_preview=script,
    )
