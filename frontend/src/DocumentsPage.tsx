
import { useCallback, useEffect, useRef, useState } from "react";

type DocumentsPageProps = {
  apiBaseUrl: string;
  token: string | null;
  isDemo: boolean;
};

type DocumentItem = {
  id: string;
  original_filename: string;
  file_type: string;
  file_size: number;
  file_hash: string;
  processing_status: string;
  created_at: string;
};

type DocumentDetail = DocumentItem & {
  extracted_text: string;
};

function getErrorMessage(data: unknown): string {
  if (typeof data === "string") return data;

  if (data && typeof data === "object") {
    const error = data as {
      detail?: unknown;
      message?: unknown;
      error?: unknown;
    };

    if (typeof error.detail === "string") return error.detail;
    if (typeof error.message === "string") return error.message;
    if (typeof error.error === "string") return error.error;

    if (Array.isArray(error.detail)) {
      return error.detail
        .map((item) => {
          if (item && typeof item === "object" && "msg" in item) {
            return String(item.msg);
          }
          return String(item);
        })
        .join(", ");
    }
  }

  return "Something went wrong. Please try again.";
}

function formatFileSize(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) {
    return `${(bytes / 1024).toFixed(1)} KB`;
  }
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
}

function formatDate(value: string): string {
  const date = new Date(value);

  if (Number.isNaN(date.getTime())) return "Date unavailable";

  return date.toLocaleString();
}

export default function DocumentsPage({
  apiBaseUrl,
  token,
  isDemo,
}: DocumentsPageProps) {
  const [documents, setDocuments] = useState<DocumentItem[]>([]);
  const [selectedDocument, setSelectedDocument] =
    useState<DocumentDetail | null>(null);

  const [loading, setLoading] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [detailLoading, setDetailLoading] = useState(false);
  const [deletingId, setDeletingId] = useState<string | null>(null);

  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [confirmDeleteId, setConfirmDeleteId] = useState<string | null>(null);

  const fileInputRef = useRef<HTMLInputElement>(null);

  const authenticated = Boolean(token) && !isDemo;

  const requestHeaders = useCallback((): HeadersInit => {
    return {
      Authorization: `Bearer ${token}`,
      Accept: "application/json",
    };
  }, [token]);

  const loadDocuments = useCallback(async () => {
    if (!authenticated || !token) return;

    try {
      const response = await fetch(
        `${apiBaseUrl}/documents?limit=100&offset=0`,
        {
          headers: requestHeaders(),
        }
      );

      const data = await response.json();

      if (!response.ok) {
        throw new Error(getErrorMessage(data));
      }

      setDocuments(Array.isArray(data) ? data : []);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Unable to load your documents."
      );
    } finally {
      setLoading(false);
    }
  }, [apiBaseUrl, authenticated, requestHeaders, token]);

  useEffect(() => {
    if (!authenticated || !token) return;

    let cancelled = false;

    fetch(`${apiBaseUrl}/documents?limit=100&offset=0`, {
      headers: {
        Authorization: `Bearer ${token}`,
        Accept: "application/json",
      },
    })
      .then(async (response) => {
        const data = await response.json();
        if (!response.ok) throw new Error(getErrorMessage(data));
        return Array.isArray(data) ? data as DocumentItem[] : [];
      })
      .then((items) => {
        if (!cancelled) setDocuments(items);
      })
      .catch((err: unknown) => {
        if (!cancelled) {
          setError(
            err instanceof Error
              ? err.message
              : "Unable to load your documents."
          );
        }
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });

    return () => {
      cancelled = true;
    };
  }, [apiBaseUrl, authenticated, token]);

  async function handleUpload() {
    if (!selectedFile || !token || uploading) return;

    setError("");
    setSuccess("");

    const extension = selectedFile.name.split(".").pop()?.toLowerCase();

    if (extension !== "pdf" && extension !== "txt") {
      setError("Only PDF and TXT documents are supported.");
      return;
    }

    if (selectedFile.size === 0) {
      setError("The selected document is empty.");
      return;
    }

    if (selectedFile.size > 10 * 1024 * 1024) {
      setError("The document must not exceed 10 MB.");
      return;
    }

    setUploading(true);

    try {
      const formData = new FormData();
      formData.append("file", selectedFile);

      const response = await fetch(`${apiBaseUrl}/documents/upload`, {
        method: "POST",
        headers: requestHeaders(),
        body: formData,
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(getErrorMessage(data));
      }

      setSelectedFile(null);

      if (fileInputRef.current) {
        fileInputRef.current.value = "";
      }

      setSuccess(
        `"${data.original_filename}" was uploaded and processed successfully.`
      );

      await loadDocuments();
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Unable to upload the document."
      );
    } finally {
      setUploading(false);
    }
  }

  async function handleViewDocument(documentId: string) {
    if (!token || detailLoading) return;

    setError("");
    setSuccess("");
    setDetailLoading(true);
    setSelectedDocument(null);
    setConfirmDeleteId(null);

    try {
      const response = await fetch(
        `${apiBaseUrl}/documents/${encodeURIComponent(documentId)}`,
        {
          headers: requestHeaders(),
        }
      );

      const data = await response.json();

      if (!response.ok) {
        throw new Error(getErrorMessage(data));
      }

      setSelectedDocument(data as DocumentDetail);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Unable to retrieve the document."
      );
    } finally {
      setDetailLoading(false);
    }
  }

  async function handleDelete(documentId: string) {
    if (!token || deletingId) return;

    setError("");
    setSuccess("");
    setDeletingId(documentId);

    try {
      const response = await fetch(
        `${apiBaseUrl}/documents/${encodeURIComponent(documentId)}`,
        {
          method: "DELETE",
          headers: requestHeaders(),
        }
      );

      const data = await response.json();

      if (!response.ok) {
        throw new Error(getErrorMessage(data));
      }

      setDocuments((current) =>
        current.filter((document) => document.id !== documentId)
      );

      if (selectedDocument?.id === documentId) {
        setSelectedDocument(null);
      }

      setConfirmDeleteId(null);
      setSuccess("Document deleted successfully.");
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Unable to delete the document."
      );
    } finally {
      setDeletingId(null);
    }
  }

  if (!authenticated) {
    return (
      <div className="documents-page">
        <style>{styles}</style>

        <div className="documents-intro">
          <h2>Document Intelligence</h2>
          <p>
            Upload, process and retrieve information from your
            enterprise documents.
          </p>
        </div>

        <div className="documents-notice">
          <div className="documents-notice-icon">▤</div>
          <h3>Sign in to access Document Intelligence</h3>
          <p>
            Document uploads and stored files are private to
            authenticated accounts. The public demo does not access
            personal documents.
          </p>
        </div>
      </div>
    );
  }

  return (
    <div className="documents-page">
      <style>{styles}</style>

      <div className="documents-intro">
        <div>
          <h2>Document Intelligence</h2>
          <p>
            Upload PDF and TXT files, extract their text and manage
            your private document collection.
          </p>
        </div>

        <button
          type="button"
          className="documents-refresh"
          onClick={() => {
            setLoading(true);
            setError("");
            void loadDocuments();
          }}
          disabled={loading}
        >
          {loading ? "Refreshing..." : "↻ Refresh"}
        </button>
      </div>

      <div className="documents-stats">
        <div className="documents-stat">
          <span>Total documents</span>
          <strong>{documents.length}</strong>
        </div>

        <div className="documents-stat">
          <span>Supported formats</span>
          <strong>PDF · TXT</strong>
        </div>

        <div className="documents-stat">
          <span>Maximum file size</span>
          <strong>10 MB</strong>
        </div>
      </div>

      <div className="documents-upload-panel">
        <div className="documents-panel-heading">
          <div className="documents-panel-icon">↑</div>
          <div>
            <h3>Upload a document</h3>
            <p>Choose a PDF or TXT file to extract its text.</p>
          </div>
        </div>

        <div className="documents-upload-controls">
          <input
            ref={fileInputRef}
            type="file"
            accept=".pdf,.txt,application/pdf,text/plain"
            disabled={uploading}
            onChange={(event) => {
              setSelectedFile(event.target.files?.[0] ?? null);
              setError("");
              setSuccess("");
            }}
          />

          <button
            type="button"
            className="documents-primary-button"
            onClick={handleUpload}
            disabled={!selectedFile || uploading}
          >
            {uploading ? "Uploading..." : "Upload document"}
          </button>
        </div>

        <p className="documents-hint">
          Supported: PDF and UTF-8 TXT · Maximum size: 10 MB.
        </p>
      </div>

      {error && (
        <div className="documents-message documents-error" role="alert">
          {error}
        </div>
      )}

      {success && (
        <div className="documents-message documents-success" role="status">
          {success}
        </div>
      )}

      <div className="documents-content">
        <div className="documents-list-panel">
          <div className="documents-list-heading">
            <div>
              <h3>Your documents</h3>
              <p>{documents.length} document(s) in your workspace</p>
            </div>
          </div>

          {loading ? (
            <div className="documents-empty">
              Loading your documents...
            </div>
          ) : documents.length === 0 ? (
            <div className="documents-empty">
              <div className="documents-empty-icon">▤</div>
              <h3>No documents yet</h3>
              <p>
                Upload your first PDF or TXT file to get started.
              </p>
            </div>
          ) : (
            <div className="documents-list">
              {documents.map((document) => (
                <div
                  className={`documents-item ${
                    selectedDocument?.id === document.id
                      ? "documents-item-selected"
                      : ""
                  }`}
                  key={document.id}
                >
                  <button
                    type="button"
                    className="documents-item-main"
                    onClick={() => handleViewDocument(document.id)}
                    disabled={detailLoading}
                  >
                    <div className="documents-file-icon">
                      {document.file_type.toLowerCase() === "pdf"
                        ? "PDF"
                        : "TXT"}
                    </div>

                    <div className="documents-file-info">
                      <strong>{document.original_filename}</strong>
                      <span>
                        {formatFileSize(document.file_size)} ·{" "}
                        {formatDate(document.created_at)}
                      </span>
                      <span className="documents-status">
                        {document.processing_status}
                      </span>
                    </div>
                  </button>

                  <div className="documents-item-actions">
                    <button
                      type="button"
                      className="documents-delete-button"
                      onClick={() => {
                        setConfirmDeleteId(
                          confirmDeleteId === document.id
                            ? null
                            : document.id
                        );
                        setError("");
                      }}
                      disabled={Boolean(deletingId)}
                      aria-label={`Delete ${document.original_filename}`}
                    >
                      Delete
                    </button>
                  </div>

                  {confirmDeleteId === document.id && (
                    <div className="documents-confirm">
                      <span>Delete this document permanently?</span>
                      <button
                        type="button"
                        onClick={() => handleDelete(document.id)}
                        disabled={deletingId === document.id}
                      >
                        {deletingId === document.id
                          ? "Deleting..."
                          : "Confirm"}
                      </button>
                      <button
                        type="button"
                        onClick={() => setConfirmDeleteId(null)}
                        disabled={Boolean(deletingId)}
                      >
                        Cancel
                      </button>
                    </div>
                  )}
                </div>
              ))}
            </div>
          )}
        </div>

        <div className="documents-detail-panel">
          <div className="documents-detail-heading">
            <div>
              <h3>Extracted document text</h3>
              <p>View the content extracted from your document.</p>
            </div>
          </div>

          {detailLoading ? (
            <div className="documents-empty">
              Retrieving document content...
            </div>
          ) : selectedDocument ? (
            <div className="documents-extracted">
              <div className="documents-extracted-meta">
                <strong>{selectedDocument.original_filename}</strong>
                <span>
                  {selectedDocument.file_type.toUpperCase()} ·{" "}
                  {formatFileSize(selectedDocument.file_size)}
                </span>
              </div>

              <pre>{selectedDocument.extracted_text}</pre>
            </div>
          ) : (
            <div className="documents-empty">
              <div className="documents-empty-icon">⌕</div>
              <h3>Select a document</h3>
              <p>
                Choose a document from your list to view its extracted
                text.
              </p>
            </div>
          )}
        </div>
      </div>

      <p className="documents-footer">
        Your uploaded documents are stored privately under your
        account. PDF extraction uses embedded text; scanned PDFs
        without a readable text layer are not supported by OCR yet.
      </p>
    </div>
  );
}

const styles = `
.documents-page { max-width: 1200px; margin: 0 auto; padding-bottom: 40px; }
.documents-intro { display: flex; align-items: center; justify-content: space-between; gap: 15px; margin-bottom: 24px; }
.documents-intro h2 { font-size: 23px; margin: 0 0 8px; }
.documents-intro p { color: var(--text-secondary, #8490a5); line-height: 1.6; margin: 0; font-size: 13px; }
.documents-refresh { border: 1px solid var(--border-color, #e2e5ed); background: transparent; color: inherit; border-radius: 9px; padding: 10px 14px; cursor: pointer; white-space: nowrap; }
.documents-refresh:disabled { opacity: .55; cursor: not-allowed; }
.documents-stats { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 14px; margin-bottom: 20px; }
.documents-stat { background: var(--card-bg, #fff); border: 1px solid var(--border-color, #e6eaf0); border-radius: 13px; padding: 17px; }
.documents-stat span { display: block; color: #8490a5; font-size: 12px; margin-bottom: 9px; }
.documents-stat strong { font-size: 20px; }
.documents-upload-panel, .documents-list-panel, .documents-detail-panel { background: var(--card-bg, #fff); border: 1px solid var(--border-color, #e6eaf0); border-radius: 15px; padding: 21px; }
.documents-upload-panel { margin-bottom: 20px; }
.documents-panel-heading { display: flex; align-items: center; gap: 12px; margin-bottom: 17px; }
.documents-panel-icon { width: 39px; height: 39px; display: grid; place-items: center; border-radius: 11px; background: #eeeaff; color: #7655d8; font-size: 23px; }
.documents-panel-heading h3, .documents-list-heading h3, .documents-detail-heading h3 { margin: 0 0 5px; font-size: 15px; }
.documents-panel-heading p, .documents-list-heading p, .documents-detail-heading p { margin: 0; color: #8490a5; font-size: 12px; }
.documents-upload-controls { display: flex; align-items: center; gap: 12px; flex-wrap: wrap; }
.documents-upload-controls input { flex: 1; min-width: 200px; font-size: 13px; color: inherit; }
.documents-primary-button { border: 0; border-radius: 9px; padding: 12px 17px; background: #7655d8; color: white; font-weight: 600; cursor: pointer; }
.documents-primary-button:disabled { opacity: .5; cursor: not-allowed; }
.documents-hint { color: #8490a5; font-size: 11px; margin: 12px 0 0; }
.documents-message { padding: 12px 15px; border-radius: 9px; margin-bottom: 15px; font-size: 13px; overflow-wrap: anywhere; }
.documents-error { background: #fff0f0; color: #a43c3c; }
.documents-success { background: #eaf8ef; color: #277447; }
.documents-content { display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); gap: 17px; align-items: start; }
.documents-list-heading, .documents-detail-heading { margin-bottom: 16px; }
.documents-empty { padding: 35px 15px; text-align: center; color: #8490a5; font-size: 13px; line-height: 1.6; }
.documents-empty h3 { color: inherit; font-size: 14px; margin: 12px 0 5px; }
.documents-empty p { margin: 0; }
.documents-empty-icon { font-size: 27px; color: #7655d8; }
.documents-list { display: flex; flex-direction: column; gap: 9px; }
.documents-item { border: 1px solid var(--border-color, #e6eaf0); border-radius: 10px; padding: 11px; }
.documents-item-selected { border-color: #9275e5; background: rgba(118,85,216,.035); }
.documents-item-main { display: flex; align-items: center; gap: 11px; width: 100%; border: 0; background: transparent; color: inherit; text-align: left; cursor: pointer; min-width: 0; padding: 0; }
.documents-item-main:disabled { cursor: wait; opacity: .65; }
.documents-file-icon { width: 39px; height: 39px; border-radius: 9px; display: grid; place-items: center; background: #eeeaff; color: #7655d8; font-size: 10px; font-weight: 700; flex-shrink: 0; }
.documents-file-info { min-width: 0; display: flex; flex-direction: column; gap: 5px; }
.documents-file-info strong { font-size: 12px; overflow-wrap: anywhere; }
.documents-file-info span { font-size: 10px; color: #8490a5; }
.documents-file-info .documents-status { color: #277447; text-transform: capitalize; }
.documents-item-actions { display: flex; justify-content: flex-end; margin-top: 8px; }
.documents-delete-button { background: transparent; border: 0; color: #b64c4c; font-size: 11px; cursor: pointer; }
.documents-delete-button:disabled { opacity: .5; cursor: not-allowed; }
.documents-confirm { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; padding-top: 10px; font-size: 11px; color: #8490a5; }
.documents-confirm button { border: 1px solid var(--border-color, #e2e5ed); border-radius: 7px; padding: 6px 9px; background: transparent; color: inherit; cursor: pointer; }
.documents-confirm button:first-of-type { color: #b64c4c; }
.documents-detail-panel { min-width: 0; }
.documents-extracted-meta { display: flex; flex-direction: column; gap: 5px; padding: 11px; background: rgba(120,120,140,.06); border-radius: 9px; margin-bottom: 13px; }
.documents-extracted-meta strong { font-size: 12px; overflow-wrap: anywhere; }
.documents-extracted-meta span { font-size: 10px; color: #8490a5; }
.documents-extracted pre { font-family: inherit; font-size: 12px; line-height: 1.75; white-space: pre-wrap; overflow-wrap: anywhere; max-height: 550px; overflow-y: auto; margin: 0; color: inherit; }
.documents-footer { margin-top: 17px; text-align: center; color: #8490a5; font-size: 11px; line-height: 1.6; }
.documents-notice { background: var(--card-bg, #fff); border: 1px solid var(--border-color, #e6eaf0); border-radius: 15px; padding: 45px 25px; text-align: center; }
.documents-notice-icon { font-size: 35px; color: #7655d8; margin-bottom: 12px; }
.documents-notice h3 { font-size: 17px; margin: 0 0 9px; }
.documents-notice p { max-width: 540px; margin: 0 auto; color: #8490a5; font-size: 13px; line-height: 1.7; }
@media (max-width: 850px) { .documents-content { grid-template-columns: 1fr; } }
@media (max-width: 600px) { .documents-intro { align-items: flex-start; } .documents-intro h2 { font-size: 20px; } .documents-stats { grid-template-columns: 1fr; } .documents-stat { padding: 13px; } .documents-upload-panel, .documents-list-panel, .documents-detail-panel { padding: 15px; } .documents-upload-controls { align-items: stretch; flex-direction: column; } .documents-primary-button { width: 100%; } }
`;
