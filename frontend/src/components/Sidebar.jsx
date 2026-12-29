import { NavLink, useNavigate } from "react-router-dom";
import {
  BriefcaseBusiness,
  LayoutDashboard,
  LogOut,
  ChevronRight,
} from "lucide-react";

import { useAuth } from "../context/AuthContext";

export default function Sidebar() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  const handleLogout = () => {
    logout();
    navigate("/login");
  };

  return (
    <aside className="sidebar">
      <div className="sidebar-brand">
        <div className="brand-icon">
          <BriefcaseBusiness size={24} />
        </div>

        <div>
          <h2>ApplyTrack</h2>
          <span>Career workspace</span>
        </div>
      </div>

      <div className="sidebar-label">WORKSPACE</div>

      <nav className="sidebar-nav">
        <NavLink to="/dashboard" className="nav-item">
          <LayoutDashboard size={20} />
          <span>Dashboard</span>
          <ChevronRight size={16} />
        </NavLink>

        <NavLink to="/applications" className="nav-item">
          <BriefcaseBusiness size={20} />
          <span>Applications</span>
          <ChevronRight size={16} />
        </NavLink>
      </nav>

      <div className="sidebar-bottom">
        <div className="sidebar-profile">
          <div className="avatar">
            {user?.name?.charAt(0).toUpperCase() || "U"}
          </div>

          <div className="profile-details">
            <strong>{user?.name}</strong>
            <span>{user?.email}</span>
          </div>
        </div>

        <button className="logout-button" onClick={handleLogout}>
          <LogOut size={19} />
          Sign out
        </button>
      </div>
    </aside>
  );
}
