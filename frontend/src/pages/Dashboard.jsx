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

const COLORS = {
  Applied: "#818cf8",
  Shortlisted: "#38bdf8",
  Interview: "#fbbf24",
  Offer: "#34d399",
  Rejected: "#f87171",
  Withdrawn: "#94a3b8",
};

export default function Dashboard() {
  const { user } = useAuth();

  const [stats, setStats] = useState(null);
  const [applications, setApplications] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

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
    } catch {
      setError("Unable to load dashboard data.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchDashboard();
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

  const chartData = [
    { name: "Applied", value: stats?.applied || 0 },
    { name: "Shortlisted", value: stats?.shortlisted || 0 },
    { name: "Interview", value: stats?.interview || 0 },
    { name: "Offer", value: stats?.offer || 0 },
    { name: "Rejected", value: stats?.rejected || 0 },
    { name: "Withdrawn", value: stats?.withdrawn || 0 },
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
                  style={{ background: COLORS[item.name] }}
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
              margin={{ top: 20, right: 10, left: -20, bottom: 20 }}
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
                          background: `${COLORS[application.status] || "#94a3b8"}18`,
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

      <footer className="dashboard-footer">
        ApplyTrack — Built for your next opportunity.
      </footer>
    </div>
  );
}
