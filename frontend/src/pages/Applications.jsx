import { useEffect, useState, useRef } from "react";

import {
  Plus,
  Search,
  Pencil,
  Trash2,
  X,
  BriefcaseBusiness,
  ExternalLink,
  Download,
  LayoutGrid,
  List,
  RefreshCw,
} from "lucide-react";

import api from "../services/api";
import KanbanBoard from "../components/KanbanBoard";

const STATUSES = [
  "Applied",
  "Shortlisted",
  "Interview",
  "Offer",
  "Rejected",
  "Withdrawn",
];

const COLORS = {
  Applied: "#818cf8",
  Shortlisted: "#38bdf8",
  Interview: "#fbbf24",
  Offer: "#34d399",
  Rejected: "#f87171",
  Withdrawn: "#94a3b8",
};

// ==========================================
// LOCAL DATE AND TIME HELPERS
// ==========================================

function toLocalDateTime(value) {
  if (!value) return "";

  const date = new Date(value);

  if (!Number.isFinite(date.getTime())) return "";

  const localDate = new Date(date.getTime() - date.getTimezoneOffset() * 60000);

  return localDate.toISOString().slice(0, 16);
}

const emptyForm = () => ({
  company_name: "",
  job_title: "",
  location: "",
  salary: "",
  status: "Applied",
  applied_date: toLocalDateTime(new Date()).slice(0, 10),
  interview_date: "",
  job_url: "",
  notes: "",
});

// ==========================================
// ERROR HANDLING
// ==========================================

function errorMessage(error) {
  const detail = error.response?.data?.detail;

  if (typeof detail === "string") return detail;

  if (Array.isArray(detail)) {
    return detail.map((item) => item.msg).join(", ");
  }

  return "Something went wrong. Please try again.";
}

// ==========================================
// CSV EXPORT FUNCTION
// ==========================================

function exportApplications(applications) {
  if (applications.length === 0) return;

  const columns = [
    ["Company", "company_name"],
    ["Job Title", "job_title"],
    ["Location", "location"],
    ["Salary", "salary"],
    ["Status", "status"],
    ["Applied Date", "applied_date"],
    ["Interview Date", "interview_date"],
    ["Job URL", "job_url"],
    ["Notes", "notes"],
  ];

  const escapeCSV = (value) => {
    let text = String(value ?? "");

    if (/^[\s\uFEFF]*[=+\-@＝＋－＠]|^[\t\r\n]/u.test(text)) {
      text = "'" + text;
    }

    return '"' + text.replace(/"/g, '""') + '"';
  };

  const headers = columns.map(([label]) => escapeCSV(label)).join(",");

  const rows = applications.map((application) =>
    columns.map(([, key]) => escapeCSV(application[key])).join(","),
  );

  const csv = [headers, ...rows].join("\r\n");

  const blob = new Blob(["\uFEFF", csv], {
    type: "text/csv;charset=utf-8;",
  });

  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");

  link.href = url;
  link.download = "applytrack_applications.csv";

  document.body.appendChild(link);
  link.click();
  link.remove();

  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

// ==========================================
// MAIN APPLICATIONS PAGE
// ==========================================

export default function Applications() {
  const [applications, setApplications] = useState([]);
  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState("");
  const [showModal, setShowModal] = useState(false);
  const [editingId, setEditingId] = useState(null);
  const [form, setForm] = useState(emptyForm);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [moving, setMoving] = useState(false);
  const [deleting, setDeleting] = useState(false);
  const [error, setError] = useState("");
  const [formError, setFormError] = useState("");
  const [success, setSuccess] = useState("");

  const mutationLock = useRef(false);

  const [viewMode, setViewMode] = useState(() => {
    return localStorage.getItem("applytrack_view") === "board"
      ? "board"
      : "list";
  });

  const busy = loading || saving || moving || deleting;

  // ==========================================
  // FETCH APPLICATIONS
  // ==========================================

  const fetchApplications = async () => {
    setLoading(true);
    setError("");

    try {
      const response = await api.get("/applications");

      setApplications(response.data);
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchApplications();
  }, []);

  // Save preferred view

  useEffect(() => {
    localStorage.setItem("applytrack_view", viewMode);
  }, [viewMode]);

  // Automatically dismiss success messages

  useEffect(() => {
    if (!success) return;

    const timer = setTimeout(() => {
      setSuccess("");
    }, 4000);

    return () => clearTimeout(timer);
  }, [success]);

  // ==========================================
  // ADD APPLICATION MODAL
  // ==========================================

  const openAddModal = () => {
    if (busy) return;

    setEditingId(null);
    setForm(emptyForm());
    setFormError("");
    setShowModal(true);
  };

  // ==========================================
  // EDIT APPLICATION MODAL
  // ==========================================

  const openEditModal = (application) => {
    if (busy) return;

    setEditingId(application.id);

    setForm({
      company_name: application.company_name || "",
      job_title: application.job_title || "",
      location: application.location || "",
      salary: application.salary ?? "",
      status: application.status || "Applied",
      applied_date: application.applied_date || "",
      interview_date: toLocalDateTime(application.interview_date),
      job_url: application.job_url || "",
      notes: application.notes || "",
    });

    setFormError("");
    setShowModal(true);
  };

  const handleChange = (event) => {
    const { name, value } = event.target;

    setForm((previous) => ({
      ...previous,
      [name]: value,
    }));
  };

  // ==========================================
  // CREATE OR UPDATE APPLICATION
  // ==========================================

  const handleSubmit = async (event) => {
    event.preventDefault();

    if (busy || mutationLock.current) return;

    if (!form.company_name.trim() || !form.job_title.trim()) {
      setFormError("Company name and job title cannot be empty.");
      return;
    }

    if (form.job_url.trim() && !/^https?:\/\//i.test(form.job_url.trim())) {
      setFormError("Job listing URL must start with http:// or https://.");
      return;
    }

    mutationLock.current = true;

    setSaving(true);
    setFormError("");
    setSuccess("");

    try {
      const originalApplication = applications.find(
        (application) => application.id === editingId,
      );

      const unchangedInterview =
        originalApplication &&
        form.interview_date ===
          toLocalDateTime(originalApplication.interview_date);

      const payload = {
        company_name: form.company_name.trim(),
        job_title: form.job_title.trim(),
        location: form.location.trim() || null,
        salary: form.salary.trim() || null,
        status: form.status,
        applied_date: form.applied_date,

        interview_date: unchangedInterview
          ? originalApplication.interview_date
          : form.interview_date
            ? new Date(form.interview_date).toISOString()
            : null,

        job_url: form.job_url.trim() || null,
        notes: form.notes.trim() || null,
      };

      if (editingId !== null) {
        await api.put(`/applications/${editingId}`, payload);

        setSuccess("Application updated successfully.");
      } else {
        await api.post("/applications", payload);

        setSuccess("Application added successfully.");
      }

      setShowModal(false);

      await fetchApplications();
    } catch (err) {
      setFormError(errorMessage(err));
    } finally {
      setSaving(false);
      mutationLock.current = false;
    }
  };

  // ==========================================
  // DELETE APPLICATION
  // ==========================================

  const handleDelete = async (application) => {
    if (busy || mutationLock.current) return;

    const confirmed = window.confirm(
      `Delete your application to ${application.company_name}?`,
    );

    if (!confirmed) return;

    mutationLock.current = true;

    setDeleting(true);
    setError("");
    setSuccess("");

    try {
      await api.delete(`/applications/${application.id}`);

      setSuccess("Application deleted successfully.");

      await fetchApplications();
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setDeleting(false);
      mutationLock.current = false;
    }
  };

  // ==========================================
  // KANBAN STATUS UPDATE - PATCH
  // ==========================================

  const handleStatusChange = async (applicationId, newStatus) => {
    if (busy || mutationLock.current || showModal) return;

    if (!STATUSES.includes(newStatus)) return;

    const application = applications.find((item) => item.id === applicationId);

    if (!application) return;

    if (application.status === newStatus) return;

    mutationLock.current = true;

    const oldStatus = application.status;

    setMoving(true);
    setError("");
    setSuccess("");

    // Optimistic UI update

    setApplications((previous) =>
      previous.map((item) =>
        item.id === applicationId
          ? {
              ...item,
              status: newStatus,
            }
          : item,
      ),
    );

    try {
      // Send only the status to the backend.
      // Other application fields remain untouched.

      const response = await api.patch(
        `/applications/${applicationId}/status`,
        {
          status: newStatus,
        },
      );

      // Synchronize with the saved database record

      setApplications((previous) =>
        previous.map((item) =>
          item.id === applicationId ? response.data : item,
        ),
      );

      setSuccess(
        `${response.data.company_name} status updated to ${response.data.status}.`,
      );
    } catch (err) {
      // Restore previous local status if request fails

      setApplications((previous) =>
        previous.map((item) =>
          item.id === applicationId
            ? {
                ...item,
                status: oldStatus,
              }
            : item,
        ),
      );

      setError(
        `Unable to confirm the status update. ${errorMessage(err)} Refresh to verify the saved status.`,
      );
    } finally {
      setMoving(false);
      mutationLock.current = false;
    }
  };

  // ==========================================
  // SEARCH AND FILTER
  // ==========================================

  const filteredApplications = applications.filter((application) => {
    const query = search.trim().toLowerCase();

    const matchesSearch =
      application.company_name.toLowerCase().includes(query) ||
      application.job_title.toLowerCase().includes(query) ||
      (application.location || "").toLowerCase().includes(query);

    const matchesStatus =
      viewMode === "board" ||
      !statusFilter ||
      application.status === statusFilter;

    return matchesSearch && matchesStatus;
  });

  // ==========================================
  // USER INTERFACE
  // ==========================================

  return (
    <div className="dashboard">
      <header className="dashboard-header">
        <div>
          <div className="eyebrow">JOB MANAGEMENT</div>

          <h1>Applications</h1>

          <p>Manage and track all your job opportunities.</p>
        </div>

        <div
          style={{
            display: "flex",
            alignItems: "center",
            gap: "12px",
            flexWrap: "wrap",
          }}
        >
          <button
            type="button"
            className="action-button"
            onClick={() => exportApplications(applications)}
            disabled={busy || Boolean(error) || applications.length === 0}
            title="Export all applications to CSV"
          >
            <Download size={19} />
            Export CSV
          </button>

          <button
            type="button"
            className="action-button"
            onClick={openAddModal}
            disabled={busy}
          >
            <Plus size={19} />
            Add application
          </button>
        </div>
      </header>

      <div className="dashboard-panel">
        {/* SEARCH AND FILTER TOOLBAR */}

        <div className="application-toolbar">
          <div className="search-box">
            <Search size={19} />

            <input
              type="text"
              placeholder="Search company, role or location..."
              value={search}
              disabled={moving}
              maxLength={150}
              onChange={(e) => setSearch(e.target.value)}
            />
          </div>

          {viewMode === "list" && (
            <select
              className="filter-select"
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
            >
              <option value="">All statuses</option>

              {STATUSES.map((status) => (
                <option key={status} value={status}>
                  {status}
                </option>
              ))}
            </select>
          )}

          {/* VIEW TOGGLE */}

          <div className="view-toggle">
            <button
              type="button"
              className={`view-toggle-button ${
                viewMode === "list" ? "view-toggle-active" : ""
              }`}
              onClick={() => setViewMode("list")}
              aria-pressed={viewMode === "list"}
              disabled={busy}
            >
              <List size={17} />
              List
            </button>

            <button
              type="button"
              className={`view-toggle-button ${
                viewMode === "board" ? "view-toggle-active" : ""
              }`}
              onClick={() => setViewMode("board")}
              aria-pressed={viewMode === "board"}
              disabled={busy}
            >
              <LayoutGrid size={17} />
              Board
            </button>
          </div>
        </div>

        <div className="applications-results-row">
          <p className="results-count">
            Showing {filteredApplications.length} of {applications.length}{" "}
            applications
          </p>

          {moving && (
            <span className="kanban-saving">
              <RefreshCw size={14} className="activity-spinning" />
              Saving status...
            </span>
          )}
        </div>

        {/* SUCCESS MESSAGE */}

        {success && (
          <div className="application-success-message" role="status">
            {success}
          </div>
        )}

        {/* ERROR MESSAGE */}

        {error && (
          <div className="error-message" role="alert">
            <p>{error}</p>

            <button
              type="button"
              className="secondary-button"
              onClick={fetchApplications}
              disabled={busy}
            >
              <RefreshCw size={15} />
              Refresh applications
            </button>
          </div>
        )}

        {/* LOADING STATE */}

        {loading ? (
          <div className="empty-state">
            <div className="spinner"></div>

            <p>Loading applications...</p>
          </div>
        ) : viewMode === "board" ? (
          /* KANBAN BOARD VIEW */

          <KanbanBoard
            applications={filteredApplications}
            onStatusChange={handleStatusChange}
            onEdit={openEditModal}
            onDelete={handleDelete}
            disabled={busy || showModal}
          />
        ) : filteredApplications.length === 0 ? (
          /* EMPTY STATE */

          <div className="empty-state">
            <BriefcaseBusiness size={44} />

            <h3>
              {applications.length === 0
                ? "No applications yet"
                : "No matching applications"}
            </h3>

            <p>
              {applications.length === 0
                ? "Add your first job opportunity to get started."
                : "Try changing your search or filters."}
            </p>

            {applications.length === 0 && (
              <button
                className="action-button"
                onClick={openAddModal}
                disabled={busy}
              >
                <Plus size={17} />
                Add your first application
              </button>
            )}
          </div>
        ) : (
          /* TABLE VIEW */

          <div className="table-wrapper">
            <table className="applications-table">
              <thead>
                <tr>
                  <th>Company</th>
                  <th>Job role</th>
                  <th>Location</th>
                  <th>Salary</th>
                  <th>Status</th>
                  <th>Applied date</th>
                  <th>Actions</th>
                </tr>
              </thead>

              <tbody>
                {filteredApplications.map((application) => (
                  <tr key={application.id}>
                    <td>
                      <div className="company-cell">
                        <div className="company-avatar">
                          {application.company_name.charAt(0).toUpperCase()}
                        </div>

                        <strong>{application.company_name}</strong>
                      </div>
                    </td>

                    <td>{application.job_title}</td>

                    <td>{application.location || "—"}</td>

                    <td>{application.salary || "—"}</td>

                    <td>
                      <span
                        className="status-pill"
                        style={{
                          color: COLORS[application.status] || "#94a3b8",

                          background: `${
                            COLORS[application.status] || "#94a3b8"
                          }18`,
                        }}
                      >
                        {application.status}
                      </span>
                    </td>

                    <td>{application.applied_date}</td>

                    <td>
                      <div className="table-actions">
                        {application.job_url &&
                          /^https?:\/\//i.test(application.job_url) && (
                            <a
                              className="table-action"
                              href={application.job_url}
                              target="_blank"
                              rel="noopener noreferrer"
                              title="Open job listing"
                              aria-label="Open job listing"
                            >
                              <ExternalLink size={17} />
                            </a>
                          )}

                        <button
                          className="table-action"
                          title="Edit application"
                          aria-label="Edit application"
                          disabled={busy}
                          onClick={() => openEditModal(application)}
                        >
                          <Pencil size={17} />
                        </button>

                        <button
                          className="table-action delete-action"
                          title="Delete application"
                          aria-label="Delete application"
                          disabled={busy}
                          onClick={() => handleDelete(application)}
                        >
                          <Trash2 size={17} />
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* ADD / EDIT MODAL */}

      {showModal && (
        <div className="modal-overlay">
          <div
            className="application-modal"
            role="dialog"
            aria-modal="true"
            aria-labelledby="modal-title"
          >
            <div className="modal-header">
              <div>
                <h2 id="modal-title">
                  {editingId !== null ? "Edit application" : "New application"}
                </h2>

                <p>Enter your job opportunity details.</p>
              </div>

              <button
                className="table-action"
                aria-label="Close dialog"
                disabled={saving}
                onClick={() => setShowModal(false)}
              >
                <X size={23} />
              </button>
            </div>

            {formError && (
              <div className="error-message" role="alert">
                {formError}
              </div>
            )}

            <form onSubmit={handleSubmit}>
              <div className="form-grid">
                <label>
                  Company name *
                  <input
                    name="company_name"
                    placeholder="e.g. Amazon"
                    value={form.company_name}
                    onChange={handleChange}
                    required
                    maxLength={100}
                  />
                </label>

                <label>
                  Job title *
                  <input
                    name="job_title"
                    placeholder="e.g. Data Analyst"
                    value={form.job_title}
                    onChange={handleChange}
                    required
                    maxLength={100}
                  />
                </label>

                <label>
                  Location
                  <input
                    name="location"
                    placeholder="e.g. Bengaluru"
                    value={form.location}
                    onChange={handleChange}
                    maxLength={150}
                  />
                </label>

                <label>
                  Salary
                  <input
                    name="salary"
                    placeholder="e.g. 6 LPA"
                    value={form.salary}
                    onChange={handleChange}
                    maxLength={100}
                  />
                </label>

                <label>
                  Application status
                  <select
                    name="status"
                    value={form.status}
                    onChange={handleChange}
                  >
                    {STATUSES.map((status) => (
                      <option key={status} value={status}>
                        {status}
                      </option>
                    ))}
                  </select>
                </label>

                <label>
                  Applied date *
                  <input
                    type="date"
                    name="applied_date"
                    value={form.applied_date}
                    onChange={handleChange}
                    required
                  />
                </label>

                <label className="full-width">
                  Interview date
                  <input
                    type="datetime-local"
                    name="interview_date"
                    value={form.interview_date}
                    onChange={handleChange}
                  />
                </label>

                <label className="full-width">
                  Job listing URL
                  <input
                    type="url"
                    name="job_url"
                    placeholder="https://..."
                    value={form.job_url}
                    onChange={handleChange}
                    maxLength={2048}
                  />
                </label>

                <label className="full-width">
                  Notes
                  <textarea
                    name="notes"
                    rows={4}
                    placeholder="Interview details, recruiter information, follow-ups..."
                    value={form.notes}
                    onChange={handleChange}
                    maxLength={10000}
                  />
                </label>
              </div>

              <div className="modal-footer">
                <button
                  type="button"
                  className="secondary-button"
                  disabled={saving}
                  onClick={() => setShowModal(false)}
                >
                  Cancel
                </button>

                <button type="submit" className="action-button" disabled={busy}>
                  {saving
                    ? "Saving..."
                    : editingId !== null
                      ? "Save changes"
                      : "Add application"}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
