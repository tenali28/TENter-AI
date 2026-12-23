
import { useEffect, useState } from "react";
import type { FormEvent } from "react";
import "./App.css";
import "./Login.css";
import "./Landing.css";
import Landing from "./Landing";
import DocumentsPage from "./DocumentsPage";
import IncidentAnalyticsPage from "./IncidentAnalyticsPage";
import AgentWorkflowsPage from "./AgentWorkflowsPage";

const API_BASE_URL = "https://tenter-ai-backend.onrender.com/api/v1";

type User = {
  id: string;
  email: string;
  full_name: string;
  role: string;
  is_active: boolean;
};

type ApiError = {
  detail?: unknown;
  error?: unknown;
  message?: unknown;
};

type Section =
  | "Overview"
  | "AI Assistant"
  | "Documents"
  | "Incident Analytics"
  | "Agent Workflows";

type DemoRAGResponse = {
  message: string;
  source: string;
  question: string;
  answer: string;
  refusal: boolean;
  refusal_reason: string | null;
  citations: number[];
  retrieved_sources: {
    citation: string;
    source_file: string;
    chunk_id: string | null;
  }[];
  model: string;
};

const navigation: Section[] = [
  "Overview",
  "AI Assistant",
  "Documents",
  "Incident Analytics",
  "Agent Workflows",
];

const demoUser: User = {
  id: "demo-user",
  email: "demo@tenter.ai",
  full_name: "Demo Visitor",
  role: "Demo Access",
  is_active: true,
};

function getErrorMessage(data: ApiError): string {
  if (typeof data.detail === "string") return data.detail;
  if (typeof data.error === "string") return data.error;
  if (typeof data.message === "string") return data.message;
  return "Something went wrong. Please try again.";
}

function LoginPage({ onLogin }: { onLogin: (token: string) => void }) {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    setLoading(true);

    try {
      const response = await fetch(`${API_BASE_URL}/auth/login`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email, password }),
      });

      const data = await response.json();

      if (!response.ok) throw new Error(getErrorMessage(data));
      if (!data.access_token) {
        throw new Error("The server did not return an access token.");
      }

      onLogin(data.access_token);
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Unable to connect to the server."
      );
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="login-page">
      <div className="login-brand-panel">
        <div className="login-brand">
          <div className="brand-mark">T</div>
          <div>
            <h2>TENter AI</h2>
            <span>Enterprise Intelligence</span>
          </div>
        </div>

        <div className="login-hero">
          <div className="login-eyebrow">
            INTELLIGENCE. AUTOMATION. INSIGHTS.
          </div>
          <h1>
            Make better
            <br />
            decisions with
            <br />
            <span>Enterprise AI.</span>
          </h1>
          <p>
            One intelligent workspace for predictive analytics,
            document intelligence, knowledge discovery and autonomous
            workflows.
          </p>
        </div>

        <div className="login-footer">
          TENter AI · Enterprise Intelligence Platform
        </div>
      </div>

      <div className="login-form-panel">
        <form className="login-form" onSubmit={handleSubmit}>
          <div className="login-form-eyebrow">WELCOME BACK</div>
          <h2>Sign in to TENter AI</h2>
          <p className="login-description">
            Enter your account details to access your workspace.
          </p>

          <label htmlFor="email">Email address</label>
          <input
            id="email"
            type="email"
            value={email}
            onChange={(event) => setEmail(event.target.value)}
            placeholder="you@company.com"
            autoComplete="username"
            required
          />

          <label htmlFor="password">Password</label>
          <input
            id="password"
            type="password"
            value={password}
            onChange={(event) => setPassword(event.target.value)}
            placeholder="Enter your password"
            autoComplete="current-password"
            required
          />

          {error && (
            <div className="login-error" role="alert">
              {error}
            </div>
          )}

          <button className="login-submit" type="submit" disabled={loading}>
            {loading ? "Signing in..." : "Sign in"}
            {!loading && <span>→</span>}
          </button>

          <div className="login-security">
            Secure authentication powered by TENter AI
          </div>
        </form>
      </div>
    </div>
  );
}

function AssistantPage() {
  const [question, setQuestion] = useState("");
  const [response, setResponse] = useState<DemoRAGResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  async function askQuestion(
    event?: FormEvent<HTMLFormElement>,
    suggestedQuestion?: string
  ) {
    event?.preventDefault();

    const submittedQuestion = (suggestedQuestion ?? question).trim();

    if (submittedQuestion.length < 3 || loading) return;

    setQuestion(submittedQuestion);
    setLoading(true);
    setError("");
    setResponse(null);

    try {
      const result = await fetch(`${API_BASE_URL}/demo/rag/ask`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Accept: "application/json",
        },
        body: JSON.stringify({ question: submittedQuestion }),
      });

      const data = await result.json();

      if (!result.ok) {
        throw new Error(getErrorMessage(data));
      }

      setResponse(data as DemoRAGResponse);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Unable to connect to the AI service. Please try again."
      );
    } finally {
      setLoading(false);
    }
  }

  function resetAssistant() {
    setQuestion("");
    setResponse(null);
    setError("");
  }

  const suggestions = [
    "What are the standard working hours?",
    "How do employees reset their passwords?",
    "How are critical incidents escalated?",
  ];

  return (
    <div className="assistant-page">
      <style>{`
        .assistant-page { max-width: 1050px; margin: 0 auto; padding-bottom: 40px; }
        .assistant-intro { margin-bottom: 26px; }
        .assistant-intro h2 { font-size: 23px; margin: 0 0 8px; }
        .assistant-intro p { color: var(--text-secondary, #8490a5); line-height: 1.6; margin: 0; }
        .assistant-panel { background: var(--card-bg, #fff); border: 1px solid var(--border-color, #e6eaf0); border-radius: 16px; padding: 25px; }
        .assistant-panel-header { display: flex; align-items: center; gap: 12px; margin-bottom: 22px; }
        .assistant-symbol { width: 42px; height: 42px; flex-shrink: 0; border-radius: 12px; display: grid; place-items: center; background: #eeeaff; color: #7655d8; font-size: 22px; }
        .assistant-panel-header h3 { margin: 0 0 4px; font-size: 16px; }
        .assistant-panel-header p { margin: 0; font-size: 12px; color: #8490a5; }
        .assistant-suggestions { display: flex; flex-wrap: wrap; gap: 9px; margin: 16px 0 24px; }
        .assistant-suggestion { border: 1px solid #e2e5ed; background: transparent; border-radius: 20px; padding: 9px 13px; font-size: 12px; cursor: pointer; color: inherit; }
        .assistant-suggestion:hover { border-color: #8565df; color: #7655d8; }
        .assistant-form { display: flex; gap: 10px; align-items: stretch; }
        .assistant-input { flex: 1; min-width: 0; padding: 14px 15px; border: 1px solid #dfe3eb; border-radius: 10px; font-size: 14px; outline: none; background: transparent; color: inherit; }
        .assistant-input:focus { border-color: #8565df; box-shadow: 0 0 0 3px rgba(133,101,223,.10); }
        .assistant-send { border: none; border-radius: 10px; padding: 0 22px; background: #7655d8; color: white; font-weight: 600; cursor: pointer; }
        .assistant-send:disabled, .assistant-suggestion:disabled { opacity: .55; cursor: not-allowed; }
        .assistant-result { margin-top: 24px; border-top: 1px solid #e9ebf0; padding-top: 22px; }
        .assistant-result-label { font-size: 11px; font-weight: 700; letter-spacing: .08em; color: #8a91a1; margin-bottom: 10px; }
        .assistant-question { padding: 13px 15px; border-radius: 10px; background: rgba(120,120,140,.07); line-height: 1.6; font-size: 14px; margin-bottom: 20px; }
        .assistant-answer { line-height: 1.75; font-size: 14px; white-space: pre-wrap; }
        .assistant-refusal { border-left: 3px solid #d69b37; padding-left: 13px; }
        .assistant-sources { margin-top: 22px; padding-top: 17px; border-top: 1px solid #e9ebf0; }
        .assistant-sources h4 { font-size: 13px; margin: 0 0 12px; }
        .assistant-source { padding: 11px 13px; margin-top: 8px; border-radius: 8px; background: rgba(120,120,140,.06); font-size: 12px; overflow-wrap: anywhere; }
        .assistant-source-name { font-weight: 600; margin-bottom: 5px; }
        .assistant-source-chunk { color: #8a91a1; font-size: 11px; }
        .assistant-error { margin-top: 16px; padding: 13px; border-radius: 9px; background: #fff0f0; color: #a43c3c; font-size: 13px; }
        .assistant-loading { margin-top: 20px; color: #7655d8; font-size: 13px; }
        .assistant-disclaimer { margin-top: 16px; font-size: 11px; line-height: 1.6; color: #8a91a1; text-align: center; }
        .assistant-result-actions { display: flex; justify-content: flex-end; margin-top: 18px; }
        .assistant-reset { border: 1px solid #e2e5ed; background: transparent; border-radius: 9px; padding: 9px 14px; font-size: 12px; cursor: pointer; color: inherit; }
        .assistant-reset:hover { border-color: #8565df; color: #7655d8; }
        @media (max-width: 600px) {
          .assistant-panel { padding: 16px; }
          .assistant-form { flex-direction: column; }
          .assistant-send { padding: 13px; }
          .assistant-intro h2 { font-size: 20px; }
        }
      `}</style>

      <div className="assistant-intro">
        <h2>Ask your enterprise knowledge base.</h2>
        <p>
          Get answers grounded in company policies, IT support
          documentation and incident response procedures.
        </p>
      </div>

      <div className="assistant-panel">
        <div className="assistant-panel-header">
          <div className="assistant-symbol">✧</div>
          <div>
            <h3>TENter AI Knowledge Assistant</h3>
            <p>Powered by retrieval-augmented generation</p>
          </div>
        </div>

        <div className="assistant-result-label">TRY A SAMPLE QUESTION</div>

        <div className="assistant-suggestions">
          {suggestions.map((item) => (
            <button
              key={item}
              type="button"
              className="assistant-suggestion"
              disabled={loading}
              onClick={() => askQuestion(undefined, item)}
            >
              {item}
            </button>
          ))}
        </div>

        <form className="assistant-form" onSubmit={askQuestion}>
          <input
            className="assistant-input"
            value={question}
            onChange={(event) => setQuestion(event.target.value)}
            placeholder="Ask a question about company policies..."
            maxLength={1000}
            minLength={3}
            required
          />
          <button
            className="assistant-send"
            type="submit"
            disabled={loading || question.trim().length < 3}
          >
            {loading ? "Thinking..." : "Ask AI →"}
          </button>
        </form>

        {loading && (
          <div className="assistant-loading" role="status">
            Retrieving relevant knowledge and generating an answer...
          </div>
        )}

        {error && (
          <div className="assistant-error" role="alert">{error}</div>
        )}

        {response && (
          <div className="assistant-result">
            <div className="assistant-result-label">YOUR QUESTION</div>
            <div className="assistant-question">{response.question}</div>
            <div className="assistant-result-label">
              {response.refusal ? "KNOWLEDGE BASE REFUSAL" : "AI RESPONSE"}
            </div>
            <div className={`assistant-answer ${response.refusal ? "assistant-refusal" : ""}`}>
              {response.answer}
            </div>

            {response.refusal_reason && (
              <p className="assistant-disclaimer">{response.refusal_reason}</p>
            )}

            <div className="assistant-sources">
              <h4>Retrieved knowledge sources</h4>
              {response.retrieved_sources.map((source, index) => (
                <div className="assistant-source" key={`${source.chunk_id ?? source.source_file}-${index}`}>
                  <div className="assistant-source-name">
                    {source.citation} {source.source_file}
                  </div>
                  <div className="assistant-source-chunk">
                    Chunk ID: {source.chunk_id ?? "Not available"}
                  </div>
                </div>
              ))}
              {response.retrieved_sources.length === 0 && (
                <p className="assistant-disclaimer">No supporting documents were retrieved.</p>
              )}
            </div>

            <p className="assistant-disclaimer">
              Model: {response.model} · Demo knowledge base ·
              AI responses should be verified against source documents.
            </p>

            <div className="assistant-result-actions">
              <button type="button" className="assistant-reset" onClick={resetAssistant}>
                + New question
              </button>
            </div>
          </div>
        )}
      </div>

      <p className="assistant-disclaimer">
        This interactive demo uses fictional NovaTech Solutions
        documents. It does not access private company information.
      </p>
    </div>
  );
}

function App() {
  const [token, setToken] = useState<string | null>(
    () => sessionStorage.getItem("tenter_access_token")
  );

  const [user, setUser] = useState<User | null>(null);
  const [authLoading, setAuthLoading] = useState(
    Boolean(sessionStorage.getItem("tenter_access_token"))
  );

  const [profileError, setProfileError] = useState("");
  const [activeSection, setActiveSection] = useState<Section>("Overview");
  const [isDemo, setIsDemo] = useState(false);
  const [showLogin, setShowLogin] = useState(false);

  useEffect(() => {
    if (!token) {
      setUser(null);
      setAuthLoading(false);
      return;
    }

    let cancelled = false;

    async function loadProfile() {
      setAuthLoading(true);
      setProfileError("");

      try {
        const result = await fetch(`${API_BASE_URL}/auth/me`, {
          headers: { Authorization: `Bearer ${token}` },
        });

        if (!result.ok) {
          throw new Error("Your session has expired. Please sign in again.");
        }

        const profile: User = await result.json();

        if (!cancelled) setUser(profile);
      } catch (err) {
        if (!cancelled) {
          sessionStorage.removeItem("tenter_access_token");
          setToken(null);
          setUser(null);
          setProfileError(
            err instanceof Error ? err.message : "Unable to load your profile."
          );
        }
      } finally {
        if (!cancelled) setAuthLoading(false);
      }
    }

    loadProfile();

    return () => {
      cancelled = true;
    };
  }, [token]);

  function handleDemo() {
    setIsDemo(true);
    setShowLogin(false);
    setActiveSection("Overview");
  }

  function handleShowLogin() {
    setIsDemo(false);
    setShowLogin(true);
    setProfileError("");
  }

  function handleLogin(accessToken: string) {
    sessionStorage.setItem("tenter_access_token", accessToken);
    setIsDemo(false);
    setShowLogin(false);
    setToken(accessToken);
    setActiveSection("Overview");
  }

  function handleLogout() {
    sessionStorage.removeItem("tenter_access_token");
    setToken(null);
    setUser(null);
    setIsDemo(false);
    setShowLogin(false);
    setProfileError("");
    setActiveSection("Overview");
  }

  if (authLoading) {
    return (
      <div className="auth-loading">
        <div className="brand-mark">T</div>
        <p>Loading your TENter AI workspace...</p>
      </div>
    );
  }

  if (!isDemo && (!token || !user)) {
    if (showLogin) {
      return (
        <>
          {profileError && (
            <div className="session-notice" role="status">{profileError}</div>
          )}
          <LoginPage onLogin={handleLogin} />
        </>
      );
    }

    return <Landing onDemo={handleDemo} onSignIn={handleShowLogin} />;
  }

  const currentUser = isDemo ? demoUser : user!;

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-mark">T</div>
          <div>
            <h2>TENter AI</h2>
            <span>Enterprise Intelligence</span>
          </div>
        </div>

        <div className="nav-label">WORKSPACE</div>

        <nav>
          {navigation.map((item, index) => (
            <button
              key={item}
              className={`nav-item ${activeSection === item ? "active" : ""}`}
              onClick={() => setActiveSection(item)}
            >
              <span className="nav-icon">
                {["▦", "✧", "▤", "◷", "⚙"][index]}
              </span>
              {item}
            </button>
          ))}
        </nav>

        <div className="sidebar-bottom">
          <div className="status-dot" />
          All systems operational
          <div className="version">TENter AI · v1.0</div>
        </div>
      </aside>

      <main className="main-content">
        <header className="topbar">
          <div>
            <span className="breadcrumb">Workspace / </span>
            <strong>{activeSection}</strong>
          </div>

          <div className="user-profile">
            <div className="avatar">
              {currentUser.full_name.charAt(0).toUpperCase()}
            </div>
            <div>
              <strong>{currentUser.full_name}</strong>
              <span>{isDemo ? "Demo Visitor" : currentUser.role}</span>
            </div>
            <button className="logout-button" onClick={handleLogout}>
              {isDemo ? "Exit Demo" : "Sign out"}
            </button>
          </div>
        </header>

        <section className="page-content">
          <div className="welcome-section">
            <div>
              <div className="eyebrow">ENTERPRISE AI PLATFORM</div>
              <h1>
                {activeSection === "Overview"
                  ? "Intelligence at work."
                  : activeSection}
              </h1>
              <p>
                Your unified workspace for predictive insights,
                knowledge discovery and intelligent automation.
              </p>
            </div>

            <div className="date-chip">
              {isDemo ? "Interactive Demo" : "Platform active"}
            </div>
          </div>

          {activeSection === "Overview" ? (
            <>
              <div className="section-heading">
                <h2>Platform overview</h2>
                <span>YOUR AI WORKSPACE</span>
              </div>

              <div className="stats-grid">
                <div className="stat-card">
                  <div className="stat-top">
                    <span>Knowledge sources</span>
                    <span className="stat-icon purple">▤</span>
                  </div>
                  <h3>02</h3>
                  <p>Documents and incident knowledge</p>
                </div>

                <div className="stat-card">
                  <div className="stat-top">
                    <span>AI capabilities</span>
                    <span className="stat-icon blue">✧</span>
                  </div>
                  <h3>04</h3>
                  <p>ML · RAG · OCR · AI Agents</p>
                </div>

                <div className="stat-card">
                  <div className="stat-top">
                    <span>API status</span>
                    <span className="stat-icon green">↗</span>
                  </div>
                  <h3 className="status-text">Ready</h3>
                  <p>Backend services configured</p>
                </div>
              </div>

              <div className="section-heading capabilities-heading">
                <h2>Explore capabilities</h2>
                <span>BUILT FOR ENTERPRISE</span>
              </div>

              <div className="capability-grid">
                <button className="capability-card" onClick={() => setActiveSection("AI Assistant")}>
                  <div className="capability-icon purple">✧</div>
                  <h3>AI Knowledge Assistant</h3>
                  <p>Ask questions and retrieve grounded answers from enterprise knowledge.</p>
                  <span>Explore assistant →</span>
                </button>

                <button className="capability-card" onClick={() => setActiveSection("Documents")}>
                  <div className="capability-icon blue">▤</div>
                  <h3>Document Intelligence</h3>
                  <p>Upload, process and extract useful information from documents.</p>
                  <span>Explore documents →</span>
                </button>

                <button className="capability-card" onClick={() => setActiveSection("Incident Analytics")}>
                  <div className="capability-icon orange">◷</div>
                  <h3>Predictive Analytics</h3>
                  <p>Use machine learning to understand and predict incident resolution.</p>
                  <span>Explore analytics →</span>
                </button>

                <button className="capability-card" onClick={() => setActiveSection("Agent Workflows")}>
                  <div className="capability-icon green">⚙</div>
                  <h3>AI Agent Workflows</h3>
                  <p>Review and approve intelligent automation plans with human oversight.</p>
                  <span>Explore workflows →</span>
                </button>
              </div>
            </>
          ) : activeSection === "AI Assistant" ? (
            <AssistantPage />
          ) : activeSection === "Documents" ? (
            <DocumentsPage
              apiBaseUrl={API_BASE_URL}
              token={token}
              isDemo={isDemo}
            />
          ) : activeSection === "Incident Analytics" ? (
            <IncidentAnalyticsPage apiBaseUrl={API_BASE_URL} />
          ) : activeSection === "Agent Workflows" ? (
            <AgentWorkflowsPage
              apiBaseUrl={API_BASE_URL}
              token={token}
              userRole={currentUser.role}
              isDemo={isDemo}
            />
          ) : (
            <div className="coming-soon">
              <div className="capability-icon purple">✧</div>
              <h2>{activeSection}</h2>
              <p>
                This workspace is ready for its backend integration.
                We'll connect its existing TENter AI services next.
              </p>
              <button onClick={() => setActiveSection("Overview")}>
                ← Back to overview
              </button>
            </div>
          )}
        </section>
      </main>
    </div>
  );
}

export default App;
