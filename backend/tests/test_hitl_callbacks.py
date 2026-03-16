from app.agents import hitl_callbacks


def test_callback_response_helpers_match_installed_nova_act_enums() -> None:
    approved = hitl_callbacks._approval_response(True)
    completed = hitl_callbacks._ui_takeover_response(True)

    if hitl_callbacks.ApprovalResponse is None:
        assert approved is True
    else:
        assert approved == hitl_callbacks.ApprovalResponse.YES

    if hitl_callbacks.UiTakeoverResponse is None:
        assert completed is True
    else:
        assert completed == hitl_callbacks.UiTakeoverResponse.COMPLETE


def test_extract_step_label_handles_sign_in_prompts() -> None:
    callbacks = hitl_callbacks.OnboardOSCallbacks("run-1", "Slack", "slack")

    assert callbacks._extract_step_label("Sign in to Slack admin and continue.") == "Login required"
