
import { useState } from "react";
import type { FormEvent } from "react";

interface IncidentInput {
  number: string;
  incident_state: string;
  contact_type: string;
  location: string;
  impact: string;
  urgency: string;
  category: string;
  subcategory: string;
  priority: string;
  assignment_group: string;
  assigned_to: string;
}

interface PredictionResult {
  message: string;
  source: string;
  incident_number: string;
  predicted_remaining_hours: number;
  prediction_unit: string;
  model_name: string;
}

const initialIncident: IncidentInput = {
  number: "DEMO-001",
  incident_state: "New",
  contact_type: "Phone",
  location: "Demo Office",
  impact: "2 - Medium",
  urgency: "2 - Medium",
  category: "Software",
  subcategory: "Internal Application",
  priority: "3 - Moderate",
  assignment_group: "Application Support",
  assigned_to: "Demo Analyst",
};

const fields: { key: keyof IncidentInput; label: string }[] = [
  { key: "number", label: "Incident Number" },
  { key: "incident_state", label: "Incident State" },
  { key: "contact_type", label: "Contact Type" },
  { key: "location", label: "Location" },
  { key: "impact", label: "Impact" },
  { key: "urgency", label: "Urgency" },
  { key: "category", label: "Category" },
  { key: "subcategory", label: "Subcategory" },
  { key: "priority", label: "Priority" },
  { key: "assignment_group", label: "Assignment Group" },
  { key: "assigned_to", label: "Assigned To" },
];

function getErrorMessage(detail: unknown): string {
  if (typeof detail === "string") return detail;
  if (detail) return JSON.stringify(detail);
  return "Unable to generate a prediction. Please try again.";
}

function IncidentAnalyticsPage({
  apiBaseUrl,
}: {
  apiBaseUrl: string;
}) {
  const [incident, setIncident] = useState<IncidentInput>(initialIncident);
  const [result, setResult] = useState<PredictionResult | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  function updateField(key: keyof IncidentInput, value: string) {
    setIncident((current) => ({ ...current, [key]: value }));
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setLoading(true);
    setError("");
    setResult(null);

    try {
      const response = await fetch(
        `${apiBaseUrl}/demo/incidents/predict`,
        {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
          },
          body: JSON.stringify(incident),
        }
      );

      const data = await response.json();

      if (!response.ok) {
        throw new Error(getErrorMessage(data.detail));
      }

      setResult(data as PredictionResult);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Could not connect to the prediction service."
      );
    } finally {
      setLoading(false);
    }
  }

  function resetForm() {
    setIncident(initialIncident);
    setResult(null);
    setError("");
  }

  const predictedHours = result
    ? result.predicted_remaining_hours
    : 0;

  const predictedDays = predictedHours / 24;

  const durationPercentage = Math.min(
    (predictedHours / 168) * 100,
    100
  );

  return (
    <div className="incident-analytics-page">
      <style>{`
        .incident-analytics-page {
          color: var(--text-primary, #e8eaf0);
          max-width: 1100px;
        }

        .incident-analytics-page .analytics-heading {
          margin-bottom: 24px;
        }

        .incident-analytics-page .analytics-heading h1 {
          margin: 0 0 8px;
          font-size: 27px;
        }

        .incident-analytics-page .analytics-heading p {
          color: var(--text-secondary, #9ba3b4);
          margin: 0;
          line-height: 1.6;
        }

        .incident-analytics-page .analytics-panel {
          background: var(--card-bg, #171c28);
          border: 1px solid var(--border-color, #303747);
          border-radius: 14px;
          padding: 24px;
          margin-bottom: 20px;
        }

        .incident-analytics-page .analytics-panel h2 {
          font-size: 18px;
          margin: 0 0 8px;
        }

        .incident-analytics-page .analytics-note {
          color: var(--text-secondary, #9ba3b4);
          font-size: 13px;
          line-height: 1.6;
          margin: 0 0 22px;
        }

        .incident-analytics-page .incident-form-grid {
          display: grid;
          grid-template-columns: repeat(2, minmax(0, 1fr));
          gap: 18px;
        }

        .incident-analytics-page .incident-field {
          display: flex;
          flex-direction: column;
          gap: 8px;
        }

        .incident-analytics-page .incident-field label {
          font-size: 13px;
          font-weight: 600;
          color: var(--text-secondary, #b5bdcc);
        }

        .incident-analytics-page .incident-field input {
          width: 100%;
          box-sizing: border-box;
          padding: 12px 13px;
          border-radius: 8px;
          border: 1px solid var(--border-color, #394355);
          background: var(--input-bg, #101522);
          color: var(--text-primary, #f1f3f8);
          font-size: 14px;
          outline: none;
        }

        .incident-analytics-page .incident-field input:focus {
          border-color: #818cf8;
        }

        .incident-analytics-page .analytics-actions {
          display: flex;
          flex-wrap: wrap;
          gap: 12px;
          margin-top: 24px;
        }

        .incident-analytics-page .analytics-button {
          border: 0;
          border-radius: 8px;
          padding: 12px 18px;
          font-size: 14px;
          font-weight: 600;
          cursor: pointer;
        }

        .incident-analytics-page .predict-button {
          background: #6366f1;
          color: white;
        }

        .incident-analytics-page .reset-button {
          background: var(--input-bg, #252c3b);
          color: var(--text-primary, #e8eaf0);
          border: 1px solid var(--border-color, #394355);
        }

        .incident-analytics-page .analytics-button:disabled {
          opacity: 0.6;
          cursor: not-allowed;
        }

        .incident-analytics-page .prediction-result {
          border-color: #36876b;
        }

        .incident-analytics-page .prediction-value {
          font-size: 38px;
          font-weight: 700;
          margin: 14px 0 8px;
          color: #42c99a;
        }

        .incident-analytics-page .prediction-days {
          color: var(--text-secondary, #aab2c1);
          font-size: 15px;
          margin-bottom: 24px;
        }

        .incident-analytics-page .duration-label {
          display: flex;
          justify-content: space-between;
          gap: 12px;
          color: var(--text-secondary, #aab2c1);
          font-size: 12px;
          margin-bottom: 9px;
        }

        .incident-analytics-page .duration-track {
          height: 10px;
          background: var(--input-bg, #303747);
          border-radius: 20px;
          overflow: hidden;
          margin-bottom: 22px;
        }

        .incident-analytics-page .duration-fill {
          height: 100%;
          background: #42c99a;
          border-radius: 20px;
          transition: width 0.4s ease;
        }

        .incident-analytics-page .result-meta {
          display: grid;
          grid-template-columns: repeat(2, minmax(0, 1fr));
          gap: 14px;
        }

        .incident-analytics-page .result-meta-item {
          padding: 14px;
          border: 1px solid var(--border-color, #303747);
          border-radius: 9px;
          min-width: 0;
          overflow-wrap: anywhere;
        }

        .incident-analytics-page .result-meta-item span {
          display: block;
          color: var(--text-secondary, #aab2c1);
          font-size: 12px;
          margin-bottom: 7px;
        }

        .incident-analytics-page .result-meta-item strong {
          font-size: 14px;
        }

        .incident-analytics-page .analytics-error {
          padding: 14px;
          border-radius: 8px;
          background: rgba(220, 65, 65, 0.12);
          border: 1px solid rgba(220, 65, 65, 0.4);
          color: #ff9999;
          margin-top: 18px;
          overflow-wrap: anywhere;
        }

        @media (max-width: 650px) {
          .incident-analytics-page .incident-form-grid,
          .incident-analytics-page .result-meta {
            grid-template-columns: 1fr;
          }

          .incident-analytics-page .analytics-panel {
            padding: 17px;
          }

          .incident-analytics-page .prediction-value {
            font-size: 31px;
          }
        }
      `}</style>

      <div className="analytics-heading">
        <h1>Predictive Incident Analytics</h1>
        <p>
          Estimate incident resolution time using TENter AI's
          trained machine learning model.
        </p>
      </div>

      <div className="analytics-panel">
        <h2>Incident details</h2>
        <p className="analytics-note">
          Enter incident information to generate a prediction.
          The form starts with fictional sample data that you can edit.
        </p>

        <form onSubmit={handleSubmit}>
          <div className="incident-form-grid">
            {fields.map((field) => (
              <div className="incident-field" key={field.key}>
                <label htmlFor={`incident-${field.key}`}>
                  {field.label}
                </label>
                <input
                  id={`incident-${field.key}`}
                  type="text"
                  value={incident[field.key]}
                  onChange={(event) =>
                    updateField(field.key, event.target.value)
                  }
                  required
                />
              </div>
            ))}
          </div>

          <div className="analytics-actions">
            <button
              className="analytics-button predict-button"
              type="submit"
              disabled={loading}
            >
              {loading ? "Generating prediction..." : "Predict resolution time"}
            </button>

            <button
              className="analytics-button reset-button"
              type="button"
              onClick={resetForm}
              disabled={loading}
            >
              Reset sample
            </button>
          </div>
        </form>

        {error && (
          <div className="analytics-error">
            {error}
          </div>
        )}
      </div>

      {result && (
        <div className="analytics-panel prediction-result">
          <h2>Prediction result</h2>

          <p className="analytics-note">
            Estimated remaining resolution time for incident{" "}
            <strong>{result.incident_number}</strong>
          </p>

          <div className="prediction-value">
            {predictedHours.toLocaleString(undefined, {
              maximumFractionDigits: 2,
            })} hours
          </div>

          <div className="prediction-days">
            Approximately {predictedDays.toFixed(2)} days
          </div>

          <div className="duration-label">
            <span>Estimated duration</span>
            <span>7-day reference scale</span>
          </div>

          <div
            className="duration-track"
            role="progressbar"
            aria-label="Estimated resolution duration on a seven-day reference scale"
            aria-valuemin={0}
            aria-valuemax={168}
            aria-valuenow={Math.min(predictedHours, 168)}
          >
            <div
              className="duration-fill"
              style={{ width: `${durationPercentage}%` }}
            />
          </div>

          <div className="result-meta">
            <div className="result-meta-item">
              <span>Prediction source</span>
              <strong>Trained ML model</strong>
            </div>

            <div className="result-meta-item">
              <span>Model</span>
              <strong>{result.model_name}</strong>
            </div>

            <div className="result-meta-item">
              <span>Prediction unit</span>
              <strong>{result.prediction_unit}</strong>
            </div>

            <div className="result-meta-item">
              <span>Incident number</span>
              <strong>{result.incident_number}</strong>
            </div>
          </div>
        </div>
      )}

      <p className="analytics-note">
        Demo note: Predictions are estimates from a trained model
        using the information provided. They are not guaranteed
        resolution times. The visual duration bar uses a seven-day
        reference scale and is not a confidence score.
      </p>
    </div>
  );
}

export default IncidentAnalyticsPage;
