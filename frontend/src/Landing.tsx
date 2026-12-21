
type LandingProps = {
  onDemo: () => void;
  onSignIn: () => void;
};

export default function Landing({
  onDemo,
  onSignIn,
}: LandingProps) {
  return (
    <div className="landing-page">
      <section className="landing-hero">
        <div className="landing-brand">
          <div className="landing-brand-mark">T</div>
          <div>
            <h2>TENter AI</h2>
            <span>Enterprise Intelligence Platform</span>
          </div>
        </div>

        <div className="landing-hero-content">
          <div className="landing-eyebrow">
            INTELLIGENCE · AUTOMATION · INSIGHTS
          </div>

          <h1>
            Intelligence that moves your enterprise{" "}
            <span>forward.</span>
          </h1>

          <p>
            A unified AI platform bringing predictive analytics,
            document intelligence, enterprise knowledge discovery
            and intelligent automation into one workspace.
          </p>

          <div className="landing-feature-list">
            <span>Machine Learning</span>
            <span>RAG & OCR</span>
            <span>AI Agents</span>
          </div>
        </div>

        <div className="landing-footer">
          TENter AI · Enterprise Intelligence Platform
        </div>
      </section>

      <section className="landing-actions-panel">
        <div className="landing-actions">
          <div className="landing-eyebrow">EXPLORE TENter AI</div>

          <h2>Discover what AI can do.</h2>

          <p className="landing-description">
            Explore an interactive demonstration of the platform's
            capabilities, workflows and intelligent features.
          </p>

          <button className="demo-button" onClick={onDemo}>
            Explore Live Demo <span>→</span>
          </button>

          <div className="landing-divider">OR</div>

          <button
            className="landing-login-button"
            onClick={onSignIn}
          >
            Sign in to your account
          </button>

          <p className="landing-note">
            Demo access does not require an account.
            Sign in for your authenticated workspace.
          </p>
        </div>
      </section>
    </div>
  );
}
