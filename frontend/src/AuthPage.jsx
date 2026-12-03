import { useState } from "react";
import { api } from "./api.js";

// Login and registration on one page, switched with a button.
export default function AuthPage({ onLogin }) {
  const [mode, setMode] = useState("login"); // "login" or "register"
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [message, setMessage] = useState("");

  async function submit(e) {
    e.preventDefault();
    setMessage("");
    try {
      if (mode === "register") {
        await api("POST", "/auth/register", { username, password });
        setMessage("Account created, you can log in now.");
        setMode("login");
      } else {
        await api("POST", "/auth/login", { username, password });
        onLogin();
      }
    } catch (err) {
      setMessage(err.message);
    }
  }

  return (
    <div className="container">
      <h1>ITU Society Membership Portal</h1>
      <h2>{mode === "login" ? "Log in" : "Register"}</h2>

      <form onSubmit={submit}>
        <label>
          Username
          <input value={username} onChange={(e) => setUsername(e.target.value)} required />
        </label>
        <label>
          Password
          <input type="password" value={password} onChange={(e) => setPassword(e.target.value)} required />
        </label>
        <button type="submit">{mode === "login" ? "Log in" : "Register"}</button>
      </form>

      {message && <p className="message">{message}</p>}

      <button className="link" onClick={() => setMode(mode === "login" ? "register" : "login")}>
        {mode === "login" ? "No account? Register" : "Have an account? Log in"}
      </button>
    </div>
  );
}
