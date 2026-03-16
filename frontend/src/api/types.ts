// Mirrors backend Pydantic models exactly.

export type Role = "software_engineer" | "designer" | "sales" | "manager"
export type ToolId = "gsuite" | "slack" | "github"

export interface EmployeeCreate {
  full_name: string
  email: string
  role: Role
  department: string
  start_date: string
  manager_name: string
  phone_number: string | null
  tools_requested: ToolId[]
  connected_service_ids: string[]
}

export type ConnectedServiceStatus = "draft" | "auth_required" | "ready" | "reauth_required" | "failed"
export type ServiceConnectionStatus = "draft" | "auth_required" | "ready" | "reauth_required" | "failed"
export type BrowserProfileStatus = "draft" | "ready" | "invalid" | "reauth_required"
export type BrowserProfileProvider = "filesystem" | "agentcore"
export type ConnectionAuthSessionStatus = "pending" | "awaiting_admin" | "captured" | "failed" | "expired"

export interface BrowserProfile {
  id: string
  provider: BrowserProfileProvider
  profile_path: string | null
  remote_profile_id: string | null
  status: BrowserProfileStatus
  last_verified_at: string | null
  created_at: string
  updated_at: string
}

export interface ConnectedService {
  name: string
  id: string
  base_url: string
  instruction_prompt: string
  status: ConnectedServiceStatus
  browser_profile_id: string | null
  last_verified_at: string | null
  last_error: string | null
  created_at: string
  updated_at: string
}

export interface ServiceConnection extends ConnectedService {
  template_id?: string
}

export interface ConnectedServiceInput {
  name: string
  base_url: string
  instruction_prompt: string
}

export interface ServiceConnectionInput {
  template_id?: string
  name: string
  base_url: string
  instruction_prompt: string
}

export interface ConnectedServiceAuthSession {
  id: string
  service_id: string
  start_url: string
  profile_path: string | null
  status: ConnectionAuthSessionStatus
  last_error: string | null
  created_at: string
  updated_at: string
}

export interface ConnectionAuthSession extends ConnectedServiceAuthSession {
  connection_id?: string
}

export interface ConnectedServiceAuthResponse {
  service: ConnectedService
  auth_session: ConnectedServiceAuthSession
}

export interface ServiceConnectionAuthResponse {
  connection: ServiceConnection
  auth_session: ConnectionAuthSession
}

export interface CompleteConnectedServiceAuthInput {
  profile_path: string | null
  remote_profile_id: string | null
}

export interface CompleteServiceConnectionAuthInput {
  profile_path: string | null
  remote_profile_id: string | null
}

export interface CompleteConnectedServiceAuthResponse {
  service: ConnectedService
  browser_profile: BrowserProfile
}

export interface CompleteServiceConnectionAuthResponse {
  connection: ServiceConnection
  browser_profile: BrowserProfile
}

export type AgentStatusValue = "queued" | "running" | "blocked" | "complete" | "failed"
export type RunStatus = "pending" | "running" | "blocked" | "complete" | "failed" | "complete_with_errors"
export type BlockerType = "approval" | "ui_takeover"
export type LogLevel = "info" | "warn" | "error" | "success"
export type HandoffStatus = "queued" | "mocked" | "skipped" | "failed"
export type HandoffReason = "missing_phone_number" | "run_not_fully_complete"
export type TemplateStatus = "active" | "draft" | "archived"
export type TemplateFieldSourceType = "employee" | "admin_input" | "constant"
export type TemplateStageType = "open_page" | "fill_fields" | "click_action" | "approval" | "verify"
export type TemplateStageStatus = "pending" | "running" | "blocked" | "complete" | "failed" | "skipped"
export type TemplateReadinessSeverity = "blocking" | "warning"
export type TemplateReadinessStatus = "ready" | "warning" | "blocked"
export type AgentExecutionMode = "nova_act"
export type RuntimeToolMode = "not_ready" | "saved_session" | "live_auth"

export interface TemplateField {
  key: string
  label: string
  source_type: TemplateFieldSourceType
  source_key: string | null
  required: boolean
  default_value: string | null
}

export interface TemplateStage {
  order: number
  type: TemplateStageType
  title: string
  instructions: string | null
  target: string | null
  field_mappings: Record<string, string>
  requires_approval: boolean
  verification_rule: string | null
  continue_on_failure: boolean
  status: TemplateStageStatus
}

export interface ServiceTemplate {
  id: string
  name: string
  slug: string
  description: string | null
  icon: string | null
  start_url: string
  is_builtin: boolean
  is_editable: boolean
  status: TemplateStatus
  created_at: string
  updated_at: string
  fields: TemplateField[]
  stages: TemplateStage[]
}

export interface ServiceTemplateInput {
  name: string
  slug: string
  description?: string | null
  icon?: string | null
  start_url: string
  fields: TemplateField[]
  stages: TemplateStage[]
}

export interface TemplateReadinessIssue {
  severity: TemplateReadinessSeverity
  code: string
  message: string
}

export interface TemplateReadinessReport {
  template_id: string
  template_name: string
  status: TemplateReadinessStatus
  issues: TemplateReadinessIssue[]
}

export interface TemplateReadinessSummary {
  ready: number
  warning: number
  blocked: number
}

export interface TemplateReadinessResponse {
  templates: TemplateReadinessReport[]
  summary: TemplateReadinessSummary
}

export interface AgentStatus {
  id: string
  tool: string
  name: string
  icon: string
  status: AgentStatusValue
  progress: number
  current_step: string | null
  completed_steps: string[]
  error: string | null
  duration_seconds: number | null
  updated_at: string
}

export interface Blocker {
  id: string
  agent_name: string
  blocker_type: BlockerType
  description: string
  screenshot_url: string | null
  step: number
  step_label: string
  resolved: boolean
  resolution: string | null
  created_at: string
}

export interface AuditEntry {
  id: string
  timestamp: string
  icon: string
  message: string
  level: LogLevel
  agent: string | null
}

export interface CompletionSummary {
  terminal_status: RunStatus
  finished_at: string
  total_tools: number
  successful_tools: number
  failed_tools: number
  duration_seconds: number
}

export interface WelcomeHandoff {
  status: HandoffStatus
  reason: HandoffReason | null
  message_preview: string
  created_at: string
}

export interface RunConnectedService {
  id: string
  name: string
  slug: string | null
  icon: string | null
  base_url: string
  instruction_prompt: string
  status: ConnectedServiceStatus
  browser_profile_id: string | null
  last_verified_at: string | null
  created_at: string | null
  updated_at: string | null
}

export interface OnboardingRun {
  id: string
  employee: EmployeeCreate
  status: RunStatus
  restart_of_run_id: string | null
  connected_services: RunConnectedService[]
  agents: AgentStatus[]
  blockers: Blocker[]
  audit_log: AuditEntry[]
  created_at: string
  archived_at: string | null
  completed_at: string | null
  duration_seconds: number | null
  completion_summary: CompletionSummary | null
  welcome_handoff: WelcomeHandoff | null
}

export interface ToolRuntimeStatus {
  tool: ToolId
  label: string
  live_enabled: boolean
  mode: RuntimeToolMode
  detail: string
}

export interface RuntimeConfig {
  app_env: string
  nova_act_available: boolean
  nova_act_api_key_set: boolean
  github_org: string | null
  agent_execution_mode: AgentExecutionMode
  nova_act_headless: boolean
  sessions_dir: string
  live_agent_ready: boolean
  all_tools_live_ready: boolean
  issues: string[]
  tools: ToolRuntimeStatus[]
}

export interface RuntimeConfigUpdate {
  nova_act_api_key?: string
  github_org?: string
  agent_execution_mode?: AgentExecutionMode
  nova_act_headless?: boolean
  persist_to_env?: boolean
}
