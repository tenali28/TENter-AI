
import { useCallback, useEffect, useState } from "react";

type AgentPlan = {
  plan_id: string;
  request_summary: string;
  intent: string;
  proposed_actions: {
    action: string;
    reason: string;
    requires_approval: boolean;
  }[];
  missing_information: string[];
  requires_human_approval: boolean;
  status: string;
  created_at?: string;
  reviewed_by?: string;
};

type ExecutionResult = {
  plan_id: string;
  request_summary: string;
  execution_status: string;
  execution_mode: string;
  executed_at: string;
  reviewed_by?: string;
  action_results: {
    action: string;
    execution_mode: string;
    result: string;
    message: string;
  }[];
  real_itsm_action_performed: boolean;
};

type ApiError = {
  detail?: unknown;
  message?: unknown;
};

type Props = {
  apiBaseUrl: string;
  token: string | null;
  userRole: string;
  isDemo: boolean;
};

function errorMessage(data: ApiError): string {
  if (typeof data.detail === "string") return data.detail;
  if (typeof data.message === "string") return data.message;
  return "Something went wrong. Please try again.";
}

export default function AgentWorkflowsPage({
  apiBaseUrl,
  token,
  userRole,
  isDemo,
}: Props) {
  const [request, setRequest] = useState("");
  const [pendingPlans, setPendingPlans] = useState<AgentPlan[]>([]);
  const [selectedPlan, setSelectedPlan] = useState<AgentPlan | null>(null);
  const [executionResult, setExecutionResult] =
    useState<ExecutionResult | null>(null);

  const [loadingPlans, setLoadingPlans] = useState(true);
  const [generating, setGenerating] = useState(false);
  const [processingId, setProcessingId] = useState("");
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  const isAdmin = userRole.toLowerCase() === "admin";
  const canCreatePlans = isAdmin || userRole.toLowerCase() === "analyst";

  const authHeaders = useCallback(() => {
    return {
      "Content-Type": "application/json",
      Accept: "application/json",
      Authorization: `Bearer ${token}`,
    };
  }, [token]);

  const loadPendingPlans = useCallback(async () => {
    if (!token) return;

    try {
      const response = await fetch(`${apiBaseUrl}/agents/pending`, {
        headers: authHeaders(),
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(errorMessage(data));
      }

      setPendingPlans(Array.isArray(data.plans) ? data.plans : []);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Unable to load pending approval requests."
      );
    } finally {
      setLoadingPlans(false);
    }
  }, [apiBaseUrl, authHeaders, token]);

  useEffect(() => {
    if (isDemo || !token || !canCreatePlans) return;

    let cancelled = false;

    fetch(`${apiBaseUrl}/agents/pending`, {
      headers: {
        "Content-Type": "application/json",
        Accept: "application/json",
        Authorization: `Bearer ${token}`,
      },
    })
      .then(async (response) => {
        const data = await response.json();
        if (!response.ok) throw new Error(errorMessage(data));
        return Array.isArray(data.plans) ? data.plans as AgentPlan[] : [];
      })
      .then((plans) => {
        if (!cancelled) setPendingPlans(plans);
      })
      .catch((err: unknown) => {
        if (!cancelled) {
          setError(
            err instanceof Error
              ? err.message
              : "Unable to load pending approval requests."
          );
        }
      })
      .finally(() => {
        if (!cancelled) setLoadingPlans(false);
      });

    return () => {
      cancelled = true;
    };
  }, [apiBaseUrl, isDemo, token, canCreatePlans]);

  async function generatePlan(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();

    if (!request.trim() || generating) return;

    setGenerating(true);
    setError("");
    setSuccess("");
    setSelectedPlan(null);
    setExecutionResult(null);

    try {
      const response = await fetch(`${apiBaseUrl}/agents/plans`, {
        method: "POST",
        headers: authHeaders(),
        body: JSON.stringify({ request: request.trim() }),
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(errorMessage(data));
      }

      const plan = data.plan as AgentPlan;
      setSelectedPlan(plan);
      setSuccess("Your AI workflow plan was generated successfully.");
      setRequest("");
      await loadPendingPlans();
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Unable to generate an AI workflow plan."
      );
    } finally {
      setGenerating(false);
    }
  }

  async function reviewPlan(
    planId: string,
    decision: "approve" | "reject"
  ) {
    if (!isAdmin || !token || processingId) return;

    setProcessingId(planId);
    setError("");
    setSuccess("");
    setExecutionResult(null);

    try {
      const response = await fetch(
        `${apiBaseUrl}/agents/${encodeURIComponent(planId)}/${decision}`,
        {
          method: "POST",
          headers: authHeaders(),
        }
      );

      const data = await response.json();

      if (!response.ok) {
        throw new Error(errorMessage(data));
      }

      if (decision === "approve" && data.plan) {
        setSelectedPlan(data.plan as AgentPlan);
        setSuccess("Plan approved. You can now execute the mock workflow.");
      } else {
        setSelectedPlan((current) =>
          current?.plan_id === planId ? null : current
        );
        setSuccess("Plan rejected successfully.");
      }

      await loadPendingPlans();
    } catch (err) {
      setError(
        err instanceof Error ? err.message : `Unable to ${decision} this plan.`
      );
    } finally {
      setProcessingId("");
    }
  }

  async function executePlan(planId: string) {
    if (!isAdmin || !token || processingId) return;

    setProcessingId(planId);
    setError("");
    setSuccess("");
    setExecutionResult(null);

    try {
      const response = await fetch(
        `${apiBaseUrl}/agents/${encodeURIComponent(planId)}/execute`,
        {
          method: "POST",
          headers: authHeaders(),
        }
      );

      const data = await response.json();

      if (!response.ok) {
        throw new Error(errorMessage(data));
      }

      setExecutionResult(data.execution as ExecutionResult);
      setSuccess("Mock execution completed successfully.");
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Unable to execute the approved workflow."
      );
    } finally {
      setProcessingId("");
    }
  }

  if (isDemo || !token) {
    return (
      <div className="agent-page">
        <div className="agent-access-card">
          <div className="agent-icon">⚙</div>
          <h2>Sign in to access Agent Workflows</h2>
          <p>
            AI workflow generation, approval and execution are available
            inside the authenticated TENter AI workspace.
          </p>
        </div>
      </div>
    );
  }

  if (!canCreatePlans) {
    return (
      <div className="agent-page">
        <div className="agent-access-card">
          <div className="agent-icon">🔒</div>
          <h2>Access restricted</h2>
          <p>
            Your account does not have permission to access Agent Workflows.
          </p>
        </div>
      </div>
    );
  }

  return (
    <div className="agent-page">
      <style>{`
        .agent-page {
          max-width: 1100px;
          margin: 0 auto;
          padding-bottom: 40px;
          color: var(--text-primary, #20283a);
        }
        .agent-intro { margin-bottom: 24px; }
        .agent-intro h2 { font-size: 22px; margin: 0 0 8px; }
        .agent-intro p {
          color: var(--text-secondary, #8490a5);
          line-height: 1.6;
          margin: 0;
        }
        .agent-panel {
          background: var(--card-bg, #fff);
          border: 1px solid var(--border-color, #e6eaf0);
          border-radius: 15px;
          padding: 22px;
          margin-bottom: 22px;
        }
        .agent-panel h3 { font-size: 16px; margin: 0 0 8px; }
        .agent-muted {
          color: var(--text-secondary, #8490a5);
          font-size: 12px;
          line-height: 1.6;
        }
        .agent-form textarea {
          display: block;
          width: 100%;
          min-height: 115px;
          resize: vertical;
          box-sizing: border-box;
          margin: 15px 0 12px;
          padding: 13px;
          border: 1px solid #dfe3eb;
          border-radius: 9px;
          background: transparent;
          color: inherit;
          font: inherit;
          font-size: 13px;
          outline: none;
        }
        .agent-form textarea:focus {
          border-color: #7655d8;
          box-shadow: 0 0 0 3px rgba(118,85,216,.10);
        }
        .agent-primary, .agent-action {
          border: 0;
          border-radius: 8px;
          padding: 11px 16px;
          font-size: 12px;
          font-weight: 600;
          cursor: pointer;
        }
        .agent-primary {
          background: #7655d8;
          color: white;
        }
        .agent-action.approve {
          background: #e8f6ed;
          color: #247a45;
        }
        .agent-action.reject {
          background: #fff0f0;
          color: #ad4141;
        }
        .agent-action.execute {
          background: #eeeaff;
          color: #6545c4;
        }
        .agent-primary:disabled, .agent-action:disabled {
          opacity: .5;
          cursor: not-allowed;
        }
        .agent-message {
          margin: 14px 0;
          padding: 12px 14px;
          border-radius: 8px;
          font-size: 12px;
          line-height: 1.6;
        }
        .agent-error { background: #fff0f0; color: #a43c3c; }
        .agent-success { background: #eaf7ef; color: #287346; }
        .agent-plan {
          border: 1px solid #e6eaf0;
          border-radius: 11px;
          padding: 17px;
          margin-top: 14px;
        }
        .agent-plan-top {
          display: flex;
          justify-content: space-between;
          gap: 12px;
          align-items: center;
          flex-wrap: wrap;
        }
        .agent-status {
          font-size: 10px;
          font-weight: 700;
          letter-spacing: .04em;
          padding: 6px 9px;
          border-radius: 20px;
          background: #fff4df;
          color: #98681a;
        }
        .agent-plan p {
          font-size: 13px;
          line-height: 1.6;
          overflow-wrap: anywhere;
        }
        .agent-plan h4 { font-size: 13px; margin: 17px 0 8px; }
        .agent-list {
          padding-left: 19px;
          font-size: 12px;
          line-height: 1.7;
        }
        .agent-list li { margin-bottom: 9px; }
        .agent-actions {
          display: flex;
          flex-wrap: wrap;
          gap: 9px;
          margin-top: 16px;
        }
        .agent-empty {
          text-align: center;
          padding: 28px 12px;
          color: #8490a5;
          font-size: 13px;
        }
        .agent-warning {
          background: #fff8e8;
          border: 1px solid #f0dfb6;
          border-radius: 9px;
          padding: 13px;
          color: #805c1b;
          font-size: 12px;
          line-height: 1.6;
          margin-top: 16px;
        }
        .agent-result {
          border: 1px solid #d9eadf;
          background: #f7fcf8;
          border-radius: 11px;
          padding: 17px;
          margin-top: 16px;
          color: #254c35;
        }
        .agent-access-card {
          max-width: 560px;
          margin: 40px auto;
          padding: 32px;
          text-align: center;
          border: 1px solid var(--border-color, #e6eaf0);
          border-radius: 15px;
          background: var(--card-bg, #fff);
        }
        .agent-access-card h2 { font-size: 19px; }
        .agent-access-card p {
          color: #8490a5;
          font-size: 13px;
          line-height: 1.7;
        }
        .agent-icon { font-size: 28px; }
        @media (max-width: 600px) {
          .agent-panel { padding: 16px; }
          .agent-intro h2 { font-size: 19px; }
        }
      `}</style>

      <div className="agent-intro">
        <h2>Plan. Review. Approve. Execute.</h2>
        <p>
          Convert natural-language requests into structured AI workflows
          with human approval and controlled execution.
        </p>
      </div>

      {error && (
        <div className="agent-message agent-error" role="alert">
          {error}
        </div>
      )}

      {success && (
        <div className="agent-message agent-success" role="status">
          {success}
        </div>
      )}

      <section className="agent-panel">
        <h3>Generate an AI workflow</h3>
        <p className="agent-muted">
          Describe the task you want TENter AI to plan. The AI will propose
          actions for human review; it will not execute them automatically.
        </p>

        <form className="agent-form" onSubmit={generatePlan}>
          <textarea
            value={request}
            onChange={(event) => setRequest(event.target.value)}
            placeholder="Example: Create an incident for the application outage reported by the finance team."
            minLength={5}
            maxLength={4000}
            required
          />
          <button
            className="agent-primary"
            type="submit"
            disabled={generating || request.trim().length < 5}
          >
            {generating ? "Generating plan..." : "✧ Generate workflow plan"}
          </button>
        </form>
        {generating && (
          <p className="agent-muted" role="status">
            The AI planner is processing your request. This may take a little
            time while the local language model responds.
          </p>
        )}
      </section>

      {selectedPlan && (
        <section className="agent-panel">
          <h3>Workflow plan</h3>
          <div className="agent-plan">
            <div className="agent-plan-top">
              <strong>{selectedPlan.request_summary}</strong>
              <span className="agent-status">{selectedPlan.status}</span>
            </div>

            <p>
              <strong>Intent:</strong> {selectedPlan.intent}
            </p>

            <h4>Proposed actions</h4>
            {selectedPlan.proposed_actions?.length ? (
              <ol className="agent-list">
                {selectedPlan.proposed_actions.map((item, index) => (
                  <li key={`${item.action}-${index}`}>
                    <strong>{item.action}</strong>
                    <br />
                    <span className="agent-muted">{item.reason}</span>
                    <br />
                    <span className="agent-muted">
                      Human approval required:{" "}
                      {item.requires_approval ? "Yes" : "No"}
                    </span>
                  </li>
                ))}
              </ol>
            ) : (
              <p className="agent-muted">No proposed actions were returned.</p>
            )}

            <h4>Missing information</h4>
            {selectedPlan.missing_information?.length ? (
              <ul className="agent-list">
                {selectedPlan.missing_information.map((item, index) => (
                  <li key={`${item}-${index}`}>{item}</li>
                ))}
              </ul>
            ) : (
              <p className="agent-muted">No missing information reported.</p>
            )}

            {selectedPlan.status === "PENDING_APPROVAL" && (
              <p className="agent-muted">
                This plan is awaiting review by an administrator.
              </p>
            )}

            {selectedPlan.status === "APPROVED" && (
              <>
                <p className="agent-muted">
                  This plan has been approved. An administrator can now
                  execute its supported actions in mock mode.
                </p>
                {isAdmin && (
                  <div className="agent-actions">
                    <button
                      className="agent-action execute"
                      disabled={Boolean(processingId)}
                      onClick={() => executePlan(selectedPlan.plan_id)}
                    >
                      {processingId === selectedPlan.plan_id
                        ? "Executing..."
                        : "Execute mock workflow"}
                    </button>
                  </div>
                )}
              </>
            )}

            {selectedPlan.status === "REJECTED" && (
              <p className="agent-muted">This plan was rejected.</p>
            )}
          </div>
        </section>
      )}

      {executionResult && (
        <section className="agent-panel">
          <h3>Execution result</h3>
          <div className="agent-result">
            <strong>{executionResult.execution_status}</strong>
            <p className="agent-muted">
              Execution mode: {executionResult.execution_mode}
            </p>
            <p className="agent-muted">
              Plan ID: {executionResult.plan_id}
            </p>
            {executionResult.action_results?.map((item, index) => (
              <div key={`${item.action}-${index}`}>
                <p>
                  <strong>{item.action}</strong>
                </p>
                <p>{item.message}</p>
                <p className="agent-muted">Result: {item.result}</p>
              </div>
            ))}
            <div className="agent-warning">
              Mock execution only. No real ITSM ticket or external system
              action was performed.
            </div>
          </div>
        </section>
      )}

      <section className="agent-panel">
        <div className="agent-plan-top">
          <div>
            <h3>Pending approvals</h3>
            <p className="agent-muted">
              Plans waiting for an administrator's decision.
            </p>
          </div>
          <button
            className="agent-action execute"
            onClick={() => {
              setLoadingPlans(true);
              setError("");
              void loadPendingPlans();
            }}
            disabled={loadingPlans}
          >
            {loadingPlans ? "Refreshing..." : "↻ Refresh"}
          </button>
        </div>

        {loadingPlans && pendingPlans.length === 0 ? (
          <div className="agent-empty">Loading pending plans...</div>
        ) : pendingPlans.length === 0 ? (
          <div className="agent-empty">
            No pending approval requests.
          </div>
        ) : (
          pendingPlans.map((plan) => (
            <div className="agent-plan" key={plan.plan_id}>
              <div className="agent-plan-top">
                <strong>{plan.request_summary}</strong>
                <span className="agent-status">{plan.status}</span>
              </div>
              <p className="agent-muted">{plan.intent}</p>
              <p className="agent-muted">
                {plan.proposed_actions?.length ?? 0} proposed action(s)
              </p>

              <div className="agent-actions">
                <button
                  className="agent-action execute"
                  onClick={() => {
                    setSelectedPlan(plan);
                    setExecutionResult(null);
                    setError("");
                    setSuccess("");
                  }}
                >
                  View plan
                </button>

                {isAdmin && (
                  <>
                    <button
                      className="agent-action approve"
                      disabled={Boolean(processingId)}
                      onClick={() => reviewPlan(plan.plan_id, "approve")}
                    >
                      {processingId === plan.plan_id
                        ? "Processing..."
                        : "Approve"}
                    </button>
                    <button
                      className="agent-action reject"
                      disabled={Boolean(processingId)}
                      onClick={() => reviewPlan(plan.plan_id, "reject")}
                    >
                      Reject
                    </button>
                  </>
                )}
              </div>
            </div>
          ))
        )}

        {!isAdmin && (
          <p className="agent-muted">
            You can generate and review plans. Only administrators can approve,
            reject or execute workflows.
          </p>
        )}
      </section>

      <div className="agent-warning">
        <strong>Human-in-the-loop safety:</strong> Every proposed action
        requires administrator approval. Execution is currently simulated
        and does not create real ITSM tickets.
      </div>
    </div>
  );
}
