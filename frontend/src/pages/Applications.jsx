import { useEffect, useState } from "react";
import {
  Plus,
  Search,
  Pencil,
  Trash2,
  X,
  BriefcaseBusiness,
  ExternalLink,
  Download,
} from "lucide-react";

import api from "../services/api";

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

const emptyForm = () => ({
  company_name: "",
  job_title: "",
  location: "",
  salary: "",
  status: "Applied",
  applied_date: new Date().toLocaleDateString("en-CA"),
  interview_date: "",
  job_url: "",
  notes: "",
});

function errorMessage(error) {
  const detail = error.response?.data?.detail;

  if (typeof detail === "string") return detail;

  if (Array.isArray(detail)) {
    return detail.map((item) => item.msg).join(", ");
  }

  return "Something went wrong. Please try again.";
}

// CSV EXPORT FUNCTION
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

export default function Applications() {
  const [applications, setApplications] = useState([]);
  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState("");
  const [showModal, setShowModal] = useState(false);
  const [editingId, setEditingId] = useState(null);
  const [form, setForm] = useState(emptyForm);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [formError, setFormError] = useState("");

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

  const openAddModal = () => {
    setEditingId(null);
    setForm(emptyForm());
    setFormError("");
    setShowModal(true);
  };

  const openEditModal = (application) => {
    setEditingId(application.id);

    setForm({
      company_name: application.company_name || "",
      job_title: application.job_title || "",
      location: application.location || "",
      salary: application.salary ?? "",
      status: application.status || "Applied",
      applied_date: application.applied_date || "",
      interview_date: application.interview_date
        ? application.interview_date.slice(0, 16)
        : "",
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

  const handleSubmit = async (event) => {
    event.preventDefault();
    setSaving(true);
    setFormError("");

    const payload = {
      company_name: form.company_name.trim(),
      job_title: form.job_title.trim(),
      location: form.location || null,
      salary: form.salary || null,
      status: form.status,
      applied_date: form.applied_date,
      interview_date: form.interview_date
        ? new Date(form.interview_date).toISOString()
        : null,
      job_url: form.job_url || null,
      notes: form.notes || null,
    };

    try {
      if (editingId !== null) {
        await api.put(`/applications/${editingId}`, payload);
      } else {
        await api.post("/applications", payload);
      }

      setShowModal(false);
      await fetchApplications();
    } catch (err) {
      setFormError(errorMessage(err));
    } finally {
      setSaving(false);
    }
  };

  const handleDelete = async (application) => {
    const confirmed = window.confirm(
      `Delete your application to ${application.company_name}?`,
    );

    if (!confirmed) return;

    try {
      await api.delete(`/applications/${application.id}`);
      await fetchApplications();
    } catch (err) {
      setError(errorMessage(err));
    }
  };

  const filteredApplications = applications.filter((application) => {
    const query = search.trim().toLowerCase();

    const matchesSearch =
      application.company_name.toLowerCase().includes(query) ||
      application.job_title.toLowerCase().includes(query);

    const matchesStatus = !statusFilter || application.status === statusFilter;

    return matchesSearch && matchesStatus;
  });

  return (
    <div className="dashboard">
      <header className="dashboard-header">
        <div>
          <div className="eyebrow">JOB MANAGEMENT</div>
          <h1>Applications</h1>
          <p>Manage and track all your job opportunities.</p>
        </div>

        {/* HEADER BUTTONS */}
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
            disabled={loading || Boolean(error) || applications.length === 0}
            title="Export all applications to CSV"
          >
            <Download size={19} />
            Export CSV
          </button>

          <button
            type="button"
            className="action-button"
            onClick={openAddModal}
          >
            <Plus size={19} />
            Add application
          </button>
        </div>
      </header>

      <div className="dashboard-panel">
        <div className="application-toolbar">
          <div className="search-box">
            <Search size={19} />

            <input
              type="text"
              placeholder="Search company or job role..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
            />
          </div>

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
        </div>

        <p className="results-count">
          Showing {filteredApplications.length} of {applications.length}{" "}
          applications
        </p>

        {error && <div className="error-message">{error}</div>}

        {loading ? (
          <div className="empty-state">
            <div className="spinner"></div>
            <p>Loading applications...</p>
          </div>
        ) : filteredApplications.length === 0 ? (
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
              <button className="action-button" onClick={openAddModal}>
                <Plus size={17} />
                Add your first application
              </button>
            )}
          </div>
        ) : (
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
                          background: `${COLORS[application.status] || "#94a3b8"}18`,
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
                            >
                              <ExternalLink size={17} />
                            </a>
                          )}

                        <button
                          className="table-action"
                          title="Edit application"
                          aria-label="Edit application"
                          onClick={() => openEditModal(application)}
                        >
                          <Pencil size={17} />
                        </button>

                        <button
                          className="table-action delete-action"
                          title="Delete application"
                          aria-label="Delete application"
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

            {formError && <div className="error-message">{formError}</div>}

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
                  />
                </label>

                <label>
                  Location
                  <input
                    name="location"
                    placeholder="e.g. Bengaluru"
                    value={form.location}
                    onChange={handleChange}
                  />
                </label>

                <label>
                  Salary
                  <input
                    name="salary"
                    placeholder="e.g. 6 LPA"
                    value={form.salary}
                    onChange={handleChange}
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

                <button
                  type="submit"
                  className="action-button"
                  disabled={saving}
                >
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
