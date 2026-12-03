import { useState } from "react";
import { api } from "./api.js";

export default function ChangePasswordPage() {
  const [oldPassword, setOldPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [message, setMessage] = useState("");

  async function submit(e) {
    e.preventDefault();
    setMessage("");
    try {
      await api("PUT", "/auth/password", { old_password: oldPassword, new_password: newPassword });
      setMessage("Password changed.");
      setOldPassword("");
      setNewPassword("");
    } catch (err) {
      setMessage(err.message);
    }
  }

  return (
    <div>
      <h2>Change password</h2>
      <form onSubmit={submit}>
        <label>
          Current password
          <input type="password" value={oldPassword} onChange={(e) => setOldPassword(e.target.value)} required />
        </label>
        <label>
          New password (min 8 characters)
          <input type="password" value={newPassword} onChange={(e) => setNewPassword(e.target.value)} required />
        </label>
        <button type="submit">Change password</button>
      </form>
      {message && <p className="message">{message}</p>}
    </div>
  );
}
