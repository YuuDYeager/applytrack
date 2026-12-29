import { useNavigate } from "react-router-dom";
import { BriefcaseBusiness, LogOut, ShieldCheck } from "lucide-react";

import { useAuth } from "../context/AuthContext";

export default function Dashboard() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  const handleLogout = () => {
    logout();
    navigate("/login");
  };

  return (
    <div className="auth-page">
      <div className="auth-card">
        <div className="brand">
          <div className="brand-icon">
            <BriefcaseBusiness size={26} />
          </div>
          <span>ApplyTrack</span>
        </div>

        <div className="success-icon">
          <ShieldCheck size={48} />
        </div>

        <h1>Welcome, {user?.name}!</h1>

        <p className="auth-subtitle">
          You have successfully logged into ApplyTrack.
        </p>

        <div className="profile-box">
          <p>Name: {user?.name}</p>
          <p>Email: {user?.email}</p>
          <p>Account ID: {user?.id}</p>
        </div>

        <button className="primary-button" onClick={handleLogout}>
          <LogOut size={18} />
          Sign out
        </button>
      </div>
    </div>
  );
}
