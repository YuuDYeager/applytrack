import { useEffect, useState } from "react";
import {
  Activity,
  Plus,
  Pencil,
  ArrowLeftRight,
  CalendarPlus,
  CalendarClock,
  CalendarX,
  Trash2,
  Trophy,
  XCircle,
  Clock,
  RefreshCw,
  ChevronDown,
  AlertCircle,
} from "lucide-react";

import api from "../services/api";

const PAGE_SIZE = 5;

const activityTypes = {
  CREATED: {
    title: "Application created",
    icon: Plus,
    color: "#818cf8",
  },
  UPDATED: {
    title: "Application updated",
    icon: Pencil,
    color: "#38bdf8",
  },
  STATUS_CHANGED: {
    title: "Status changed",
    icon: ArrowLeftRight,
    color: "#a78bfa",
  },
  INTERVIEW_SCHEDULED: {
    title: "Interview scheduled",
    icon: CalendarPlus,
    color: "#34d399",
  },
  INTERVIEW_RESCHEDULED: {
    title: "Interview rescheduled",
    icon: CalendarClock,
    color: "#fbbf24",
  },
  INTERVIEW_CANCELLED: {
    title: "Interview cancelled",
    icon: CalendarX,
    color: "#fb923c",
  },
  DELETED: {
    title: "Application deleted",
    icon: Trash2,
    color: "#f87171",
  },
};

const statusColors = {
  Applied: "#818cf8",
  Shortlisted: "#38bdf8",
  Interview: "#fbbf24",
  Offer: "#34d399",
  Rejected: "#f87171",
  Withdrawn: "#94a3b8",
};

function getActivityConfig(activity) {
  if (activity.action === "STATUS_CHANGED" && activity.new_status === "Offer") {
    return {
      title: "Offer received",
      icon: Trophy,
      color: "#34d399",
    };
  }

  if (
    activity.action === "STATUS_CHANGED" &&
    activity.new_status === "Rejected"
  ) {
    return {
      title: "Application rejected",
      icon: XCircle,
      color: "#f87171",
    };
  }

  return (
    activityTypes[activity.action] || {
      title: "Application activity",
      icon: Activity,
      color: "#94a3b8",
    }
  );
}

function getRelativeTime(date, now) {
  const timestamp = new Date(date).getTime();

  if (!Number.isFinite(timestamp)) {
    return "Unknown time";
  }

  const seconds = Math.max(0, Math.floor((now - timestamp) / 1000));

  if (seconds < 60) {
    return "Just now";
  }

  const minutes = Math.floor(seconds / 60);

  if (minutes < 60) {
    return `${minutes} minute${minutes === 1 ? "" : "s"} ago`;
  }

  const hours = Math.floor(minutes / 60);

  if (hours < 24) {
    return `${hours} hour${hours === 1 ? "" : "s"} ago`;
  }

  const days = Math.floor(hours / 24);

  if (days < 7) {
    return `${days} day${days === 1 ? "" : "s"} ago`;
  }

  return new Date(date).toLocaleDateString("en-IN", {
    day: "numeric",
    month: "short",
    year: "numeric",
  });
}

function StatusBadge({ status }) {
  if (!status) return null;

  const color = statusColors[status] || "#94a3b8";

  return (
    <span
      style={{
        color,
        background: `${color}18`,
        border: `1px solid ${color}30`,
        padding: "4px 9px",
        borderRadius: "6px",
        fontSize: "11px",
        fontWeight: 600,
      }}
    >
      {status}
    </span>
  );
}

export default function ActivityTimeline() {
  const [activities, setActivities] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [filter, setFilter] = useState("");
  const [visibleCount, setVisibleCount] = useState(PAGE_SIZE);
  const [hasMore, setHasMore] = useState(false);
  const [refreshKey, setRefreshKey] = useState(0);
  const [now, setNow] = useState(Date.now());

  useEffect(() => {
    const controller = new AbortController();

    async function fetchActivities() {
      setLoading(true);
      setError("");

      try {
        const params = {
          limit: Math.min(visibleCount + 1, 100),
        };

        if (filter) {
          params.action = filter;
        }

        const response = await api.get("/activities", {
          params,
          signal: controller.signal,
        });

        if (controller.signal.aborted) return;

        const data = response.data;

        setActivities(data.slice(0, visibleCount));

        setHasMore(data.length > visibleCount && visibleCount < 99);

        setNow(Date.now());
      } catch (err) {
        if (controller.signal.aborted) return;

        setError("Unable to load recent activities.");
      } finally {
        if (!controller.signal.aborted) {
          setLoading(false);
        }
      }
    }

    fetchActivities();

    return () => controller.abort();
  }, [filter, visibleCount, refreshKey]);

  useEffect(() => {
    const interval = setInterval(() => {
      setNow(Date.now());
    }, 30000);

    return () => clearInterval(interval);
  }, []);

  function handleFilterChange(event) {
    setFilter(event.target.value);
    setVisibleCount(PAGE_SIZE);
    setActivities([]);
    setHasMore(false);
    setError("");
  }

  function handleRefresh() {
    setVisibleCount(PAGE_SIZE);
    setRefreshKey((previous) => previous + 1);
  }

  return (
    <section className="dashboard-panel activity-panel">
      {/* Header */}

      <div className="activity-header">
        <div>
          <div className="activity-heading">
            <Activity size={21} color="#818cf8" />
            <h2>Recent Activity</h2>
          </div>

          <p className="activity-subtitle">
            Track every milestone in your job search journey.
          </p>
        </div>

        <div className="activity-controls">
          <select
            className="activity-filter"
            value={filter}
            onChange={handleFilterChange}
            aria-label="Filter activity type"
          >
            <option value="">All activities</option>

            {Object.entries(activityTypes).map(([value, config]) => (
              <option key={value} value={value}>
                {config.title}
              </option>
            ))}
          </select>

          <button
            type="button"
            className="activity-refresh"
            onClick={handleRefresh}
            disabled={loading}
            title="Refresh activities"
            aria-label="Refresh activities"
          >
            <RefreshCw
              size={17}
              className={loading ? "activity-spinning" : ""}
            />
          </button>
        </div>
      </div>

      {/* Loading State */}

      {loading && activities.length === 0 && (
        <div className="activity-empty">
          <RefreshCw size={30} className="activity-spinning" />

          <p>Loading your activities...</p>
        </div>
      )}

      {/* Error State */}

      {error && (
        <div className="activity-empty">
          <AlertCircle size={30} color="#f87171" />

          <p>{error}</p>

          <button
            type="button"
            className="activity-load-more"
            onClick={handleRefresh}
          >
            Try again
          </button>
        </div>
      )}

      {/* Empty State */}

      {!loading && !error && activities.length === 0 && (
        <div className="activity-empty">
          <Activity size={36} color="#818cf8" />

          <h3>No activities yet</h3>

          <p>
            {filter
              ? "No activities match this filter."
              : "Your application updates will appear here automatically."}
          </p>
        </div>
      )}

      {/* Timeline */}

      {!error && activities.length > 0 && (
        <div className="activity-timeline">
          {activities.map((activity) => {
            const config = getActivityConfig(activity);
            const Icon = config.icon;

            return (
              <div className="activity-item" key={activity.id}>
                <div
                  className="activity-icon"
                  style={{
                    color: config.color,
                    background: `${config.color}18`,
                    border: `1px solid ${config.color}30`,
                  }}
                >
                  <Icon size={19} />
                </div>

                <div className="activity-content">
                  <div className="activity-title-row">
                    <h3>{config.title}</h3>

                    <span
                      className="activity-time"
                      title={new Date(activity.created_at).toLocaleString(
                        "en-IN",
                      )}
                    >
                      <Clock size={12} />

                      {getRelativeTime(activity.created_at, now)}
                    </span>
                  </div>

                  <p className="activity-company">
                    {activity.company_name}
                    {" · "}
                    {activity.job_title}
                  </p>

                  <p className="activity-description">{activity.description}</p>

                  {activity.action === "STATUS_CHANGED" && (
                    <div className="activity-status-transition">
                      <StatusBadge status={activity.old_status} />

                      <ArrowLeftRight size={13} color="#64748b" />

                      <StatusBadge status={activity.new_status} />
                    </div>
                  )}

                  {activity.action === "CREATED" && activity.new_status && (
                    <div className="activity-status-transition">
                      <StatusBadge status={activity.new_status} />
                    </div>
                  )}
                </div>
              </div>
            );
          })}
        </div>
      )}

      {/* Load More */}

      {!error && hasMore && (
        <button
          type="button"
          className="activity-load-more"
          disabled={loading}
          onClick={() =>
            setVisibleCount((previous) => Math.min(previous + PAGE_SIZE, 99))
          }
        >
          {loading ? (
            <RefreshCw size={16} className="activity-spinning" />
          ) : (
            <ChevronDown size={16} />
          )}

          {loading ? "Loading..." : "Load more activities"}
        </button>
      )}

      {!error && !loading && activities.length >= 99 && (
        <p className="activity-subtitle">
          Showing the latest 99 matching activities.
        </p>
      )}
    </section>
  );
}
