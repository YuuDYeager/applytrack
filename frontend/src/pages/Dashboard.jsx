import { useEffect, useState } from "react";
import { Link } from "react-router-dom";

import {
  BriefcaseBusiness,
  CalendarDays,
  Trophy,
  TrendingUp,
  Plus,
  ArrowUpRight,
  RefreshCw,
  Clock,
  CalendarCheck,
  MapPin,
} from "lucide-react";

import {
  PieChart,
  Pie,
  Cell,
  Tooltip,
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
} from "recharts";

import { useAuth } from "../context/AuthContext";
import api from "../services/api";
import ActivityTimeline from "../components/ActivityTimeline";

const COLORS = {
  Applied: "#818cf8",
  Shortlisted: "#38bdf8",
  Interview: "#fbbf24",
  Offer: "#34d399",
  Rejected: "#f87171",
  Withdrawn: "#94a3b8",
};

const CLOSED_STATUSES = ["Rejected", "Withdrawn", "Offer"];

// Calculate calendar days remaining until an interview

function getDaysRemaining(date, now) {
  const today = new Date(now);
  const interview = new Date(date);

  const todayUTC = Date.UTC(
    today.getFullYear(),
    today.getMonth(),
    today.getDate(),
  );

  const interviewUTC = Date.UTC(
    interview.getFullYear(),
    interview.getMonth(),
    interview.getDate(),
  );

  return Math.round((interviewUTC - todayUTC) / 86400000);
}

// Generate countdown text

function getCountdown(date, now) {
  const days = getDaysRemaining(date, now);

  if (days === 0) return "Today";
  if (days === 1) return "Tomorrow";

  return `In ${days} days`;
}

// Format interview time

function formatInterviewTime(date) {
  return new Date(date).toLocaleTimeString("en-IN", {
    hour: "numeric",
    minute: "2-digit",
    hour12: true,
  });
}

// Format full interview date

function formatInterviewDate(date) {
  return new Date(date).toLocaleDateString("en-IN", {
    weekday: "long",
    day: "numeric",
    month: "long",
    year: "numeric",
  });
}

export default function Dashboard() {
  const { user } = useAuth();

  const [stats, setStats] = useState(null);
  const [applications, setApplications] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [now, setNow] = useState(Date.now());

  const fetchDashboard = async () => {
    setLoading(true);
    setError("");

    try {
      const [statsResponse, applicationsResponse] = await Promise.all([
        api.get("/dashboard"),
        api.get("/applications"),
      ]);

      setStats(statsResponse.data);
      setApplications(applicationsResponse.data);
      setNow(Date.now());
    } catch {
      setError("Unable to load dashboard data.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchDashboard();
  }, []);

  // Update interview countdowns every minute

  useEffect(() => {
    const timer = setInterval(() => {
      setNow(Date.now());
    }, 60000);

    return () => clearInterval(timer);
  }, []);

  if (loading) {
    return (
      <div className="dashboard-loading">
        <div className="spinner"></div>
        <p>Loading your dashboard...</p>
      </div>
    );
  }

  if (error) {
    return (
      <div className="dashboard-error">
        <p>{error}</p>

        <button className="action-button" onClick={fetchDashboard}>
          <RefreshCw size={17} />
          Try again
        </button>
      </div>
    );
  }

  // Filter and sort upcoming interviews

  const upcomingInterviews = applications
    .filter((application) => {
      if (!application.interview_date) return false;

      if (CLOSED_STATUSES.includes(application.status)) {
        return false;
      }

      const interviewTime = new Date(application.interview_date).getTime();

      return Number.isFinite(interviewTime) && interviewTime >= now;
    })
    .sort(
      (a, b) =>
        new Date(a.interview_date).getTime() -
        new Date(b.interview_date).getTime(),
    );

  const chartData = [
    { name: "Applied", value: stats?.applied || 0 },
    {
      name: "Shortlisted",
      value: stats?.shortlisted || 0,
    },
    {
      name: "Interview",
      value: stats?.interview || 0,
    },
    { name: "Offer", value: stats?.offer || 0 },
    {
      name: "Rejected",
      value: stats?.rejected || 0,
    },
    {
      name: "Withdrawn",
      value: stats?.withdrawn || 0,
    },
  ];

  const pieData = chartData.filter((item) => item.value > 0);

  const cards = [
    {
      title: "Total applications",
      value: stats?.total || 0,
      icon: BriefcaseBusiness,
      color: "#818cf8",
      description: "All tracked opportunities",
    },
    {
      title: "Interviews",
      value: stats?.interview || 0,
      icon: CalendarDays,
      color: "#fbbf24",
      description: "Currently in interview stage",
    },
    {
      title: "Offers received",
      value: stats?.offer || 0,
      icon: Trophy,
      color: "#34d399",
      description: "Current job offers",
    },
    {
      title: "Success rate",
      value: `${stats?.success_rate || 0}%`,
      icon: TrendingUp,
      color: "#38bdf8",
      description: "Offers per application",
    },
  ];

  const tooltipStyle = {
    backgroundColor: "#172033",
    border: "1px solid #334155",
    borderRadius: "10px",
    color: "#f8fafc",
  };

  return (
    <div className="dashboard">
      <header className="dashboard-header">
        <div>
          <div className="eyebrow">YOUR CAREER WORKSPACE</div>

          <h1>Welcome back, {user?.name?.split(" ")[0]}!</h1>

          <p>Here's what's happening with your job search.</p>
        </div>

        <Link to="/applications" className="action-button">
          <Plus size={19} />
          Manage applications
        </Link>
      </header>

      {/* STATISTICS CARDS */}

      <section className="stats-grid">
        {cards.map((card) => {
          const Icon = card.icon;

          return (
            <div className="stat-card" key={card.title}>
              <div className="stat-top">
                <span>{card.title}</span>

                <div
                  className="stat-icon"
                  style={{
                    color: card.color,
                    background: `${card.color}18`,
                  }}
                >
                  <Icon size={22} />
                </div>
              </div>

              <h2>{card.value}</h2>

              <p>{card.description}</p>
            </div>
          );
        })}
      </section>

      {/* UPCOMING INTERVIEW TRACKER */}

      <section className="dashboard-panel" style={{ marginBottom: "24px" }}>
        <div className="recent-header">
          <div className="panel-heading">
            <h2
              style={{
                display: "flex",
                alignItems: "center",
                gap: "10px",
              }}
            >
              <CalendarCheck size={23} color="#818cf8" />
              Upcoming interviews
            </h2>

            <p>Stay prepared for your next opportunity</p>
          </div>

          <span
            style={{
              color: "#a5b4fc",
              background: "#818cf818",
              padding: "7px 12px",
              borderRadius: "20px",
              fontSize: "13px",
              fontWeight: "600",
              whiteSpace: "nowrap",
            }}
          >
            {upcomingInterviews.length} scheduled
          </span>
        </div>

        {upcomingInterviews.length === 0 ? (
          <div
            className="empty-state"
            style={{
              padding: "30px 15px",
            }}
          >
            <CalendarDays size={42} color="#64748b" />

            <h3>No upcoming interviews</h3>

            <p>
              Schedule an interview in your applications and it will appear here
              automatically.
            </p>

            <Link to="/applications" className="action-button">
              <Plus size={17} />
              Manage applications
            </Link>
          </div>
        ) : (
          <div
            style={{
              display: "flex",
              flexDirection: "column",
              gap: "12px",
              marginTop: "18px",
            }}
          >
            {upcomingInterviews.map((application) => {
              const interviewDate = new Date(application.interview_date);

              const days = getDaysRemaining(application.interview_date, now);

              const countdownColor =
                days === 0 ? "#f87171" : days === 1 ? "#fbbf24" : "#818cf8";

              return (
                <div
                  key={application.id}
                  style={{
                    display: "flex",
                    alignItems: "center",
                    flexWrap: "wrap",
                    gap: "16px",
                    padding: "18px",
                    background: "#172033",
                    border: "1px solid #263247",
                    borderRadius: "12px",
                  }}
                >
                  {/* CALENDAR DATE */}

                  <div
                    style={{
                      minWidth: "68px",
                      padding: "12px",
                      borderRadius: "12px",
                      background: "#818cf818",
                      textAlign: "center",
                      border: "1px solid #818cf830",
                    }}
                  >
                    <div
                      style={{
                        color: "#a5b4fc",
                        fontSize: "12px",
                        fontWeight: "700",
                        letterSpacing: "1px",
                      }}
                    >
                      {interviewDate
                        .toLocaleDateString("en-IN", {
                          month: "short",
                        })
                        .toUpperCase()}
                    </div>

                    <div
                      style={{
                        color: "#f8fafc",
                        fontSize: "28px",
                        fontWeight: "700",
                        lineHeight: "1.3",
                      }}
                    >
                      {String(interviewDate.getDate()).padStart(2, "0")}
                    </div>
                  </div>

                  {/* INTERVIEW INFORMATION */}

                  <div
                    style={{
                      flex: "1 1 200px",
                      minWidth: "0",
                    }}
                  >
                    <h3
                      style={{
                        margin: "0 0 5px",
                        color: "#f8fafc",
                        fontSize: "17px",
                      }}
                    >
                      {application.company_name}
                    </h3>

                    <p
                      style={{
                        margin: "0 0 10px",
                        color: "#94a3b8",
                        fontSize: "14px",
                      }}
                    >
                      {application.job_title}
                    </p>

                    <div
                      style={{
                        display: "flex",
                        alignItems: "center",
                        flexWrap: "wrap",
                        gap: "14px",
                        color: "#94a3b8",
                        fontSize: "13px",
                      }}
                    >
                      <span
                        style={{
                          display: "flex",
                          alignItems: "center",
                          gap: "6px",
                        }}
                      >
                        <CalendarDays size={15} />

                        {formatInterviewDate(application.interview_date)}
                      </span>

                      <span
                        style={{
                          display: "flex",
                          alignItems: "center",
                          gap: "6px",
                        }}
                      >
                        <Clock size={15} />

                        {formatInterviewTime(application.interview_date)}
                      </span>

                      {application.location && (
                        <span
                          style={{
                            display: "flex",
                            alignItems: "center",
                            gap: "6px",
                          }}
                        >
                          <MapPin size={15} />

                          {application.location}
                        </span>
                      )}
                    </div>
                  </div>

                  {/* COUNTDOWN */}

                  <div
                    style={{
                      display: "flex",
                      flexDirection: "column",
                      alignItems: "flex-end",
                      gap: "8px",
                    }}
                  >
                    <span
                      style={{
                        color: countdownColor,
                        background: `${countdownColor}18`,
                        padding: "7px 12px",
                        borderRadius: "20px",
                        fontSize: "13px",
                        fontWeight: "600",
                        whiteSpace: "nowrap",
                      }}
                    >
                      {getCountdown(application.interview_date, now)}
                    </span>

                    <Link to="/applications" className="view-all">
                      View applications
                      <ArrowUpRight size={14} />
                    </Link>
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </section>

      {/* ANALYTICS CHARTS */}

      <section className="charts-grid">
        <div className="dashboard-panel">
          <div className="panel-heading">
            <h2>Application breakdown</h2>
            <p>Distribution by current status</p>
          </div>

          {pieData.length > 0 ? (
            <div className="pie-container">
              <ResponsiveContainer width="100%" height={250}>
                <PieChart>
                  <Pie
                    data={pieData}
                    dataKey="value"
                    nameKey="name"
                    innerRadius={65}
                    outerRadius={100}
                    paddingAngle={3}
                    stroke="none"
                  >
                    {pieData.map((entry) => (
                      <Cell key={entry.name} fill={COLORS[entry.name]} />
                    ))}
                  </Pie>

                  <Tooltip contentStyle={tooltipStyle} />
                </PieChart>
              </ResponsiveContainer>

              <div className="pie-center">
                <strong>{stats?.total || 0}</strong>
                <span>Total jobs</span>
              </div>
            </div>
          ) : (
            <div className="empty-state">No applications yet.</div>
          )}

          <div className="chart-legend">
            {chartData.map((item) => (
              <div className="legend-item" key={item.name}>
                <span
                  className="legend-dot"
                  style={{
                    background: COLORS[item.name],
                  }}
                />

                <span>{item.name}</span>

                <strong>{item.value}</strong>
              </div>
            ))}
          </div>
        </div>

        <div className="dashboard-panel">
          <div className="panel-heading">
            <h2>Application pipeline</h2>

            <p>Track your progress across every stage</p>
          </div>

          <ResponsiveContainer width="100%" height={320}>
            <BarChart
              data={chartData}
              margin={{
                top: 20,
                right: 10,
                left: -20,
                bottom: 20,
              }}
            >
              <CartesianGrid
                stroke="#263247"
                strokeDasharray="4 4"
                vertical={false}
              />

              <XAxis
                dataKey="name"
                stroke="#64748b"
                fontSize={10}
                tickLine={false}
                axisLine={false}
                interval={0}
              />

              <YAxis
                stroke="#64748b"
                allowDecimals={false}
                tickLine={false}
                axisLine={false}
              />

              <Tooltip
                contentStyle={tooltipStyle}
                cursor={{ fill: "#263247" }}
              />

              <Bar dataKey="value" name="Applications" radius={[6, 6, 0, 0]}>
                {chartData.map((entry) => (
                  <Cell key={entry.name} fill={COLORS[entry.name]} />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </div>
      </section>

      {/* RECENT APPLICATIONS */}

      <section className="dashboard-panel">
        <div className="recent-header">
          <div className="panel-heading">
            <h2>Recent applications</h2>

            <p>Your latest job opportunities</p>
          </div>

          <Link to="/applications" className="view-all">
            View all <ArrowUpRight size={16} />
          </Link>
        </div>

        {applications.length === 0 ? (
          <div className="empty-state">
            <BriefcaseBusiness size={38} />

            <h3>No applications yet</h3>

            <p>Your tracked jobs will appear here.</p>
          </div>
        ) : (
          <div className="table-wrapper">
            <table className="applications-table">
              <thead>
                <tr>
                  <th>Company</th>
                  <th>Job role</th>
                  <th>Status</th>
                  <th>Applied date</th>
                </tr>
              </thead>

              <tbody>
                {applications.slice(0, 5).map((application) => (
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
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      {/* APPLICATION ACTIVITY TIMELINE */}

      <ActivityTimeline />

      {/* DASHBOARD FOOTER */}

      <footer className="dashboard-footer">
        ApplyTrack — Built for your next opportunity.
      </footer>
    </div>
  );
}
