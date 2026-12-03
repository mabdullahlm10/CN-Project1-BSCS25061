import { useEffect, useState } from "react";
import { api } from "./api.js";
import AuthPage from "./AuthPage.jsx";
import ApplicationsPage from "./ApplicationsPage.jsx";
import ChangePasswordPage from "./ChangePasswordPage.jsx";

export default function App() {
  const [user, setUser] = useState(null); // {id, username, role} or null
  const [page, setPage] = useState("applications");
  const [loading, setLoading] = useState(true);

  // The frontend cannot read the HttpOnly cookie, so it asks the backend who is logged in.
  async function loadUser() {
    try {
      setUser(await api("GET", "/auth/me"));
    } catch {
      setUser(null);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadUser();
  }, []);

  async function logout() {
    await api("POST", "/auth/logout");
    setUser(null);
  }

  if (loading) return <p className="container">Loading...</p>;

  if (!user) return <AuthPage onLogin={loadUser} />;

  return (
    <div className="container">
      <header>
        <h1>ITU Society Membership Portal</h1>
        <p>
          Logged in as <b>{user.username}</b> ({user.role})
        </p>
        <nav>
          <button onClick={() => setPage("applications")}>Applications</button>
          <button onClick={() => setPage("password")}>Change password</button>
          <button onClick={logout}>Log out</button>
        </nav>
      </header>

      {page === "applications" && <ApplicationsPage user={user} />}
      {page === "password" && <ChangePasswordPage />}
    </div>
  );
}
