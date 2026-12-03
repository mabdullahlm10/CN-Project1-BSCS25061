import { useEffect, useState } from "react";
import { api } from "./api.js";

const SOCIETIES = ["Tech", "Debating", "Sports", "Arts", "Music"];

// The form (4 fields) plus the list of stored records.
export default function ApplicationsPage({ user }) {
  const [form, setForm] = useState({ full_name: "", roll_number: "", society: "Tech", phone: "" });
  const [records, setRecords] = useState([]);
  const [message, setMessage] = useState("");

  async function loadRecords() {
    try {
      setRecords(await api("GET", "/applications"));
    } catch (err) {
      setMessage(err.message);
    }
  }

  useEffect(() => {
    loadRecords();
  }, []);

  function update(field, value) {
    setForm({ ...form, [field]: value });
  }

  async function submit(e) {
    e.preventDefault();
    setMessage("");
    try {
      await api("POST", "/applications", form);
      setMessage("Application submitted.");
      setForm({ full_name: "", roll_number: "", society: "Tech", phone: "" });
      loadRecords();
    } catch (err) {
      setMessage(err.message);
    }
  }

  // Admin-only on the backend; a normal user gets 403 if they try.
  async function remove(id) {
    setMessage("");
    try {
      await api("DELETE", "/applications/" + id);
      loadRecords();
    } catch (err) {
      setMessage(err.message);
    }
  }

  return (
    <div>
      <h2>Apply for a society</h2>
      <form onSubmit={submit}>
        <label>
          Full name
          <input value={form.full_name} onChange={(e) => update("full_name", e.target.value)} required />
        </label>
        <label>
          Roll number
          <input value={form.roll_number} onChange={(e) => update("roll_number", e.target.value)} required />
        </label>
        <label>
          Society
          <select value={form.society} onChange={(e) => update("society", e.target.value)}>
            {SOCIETIES.map((s) => (
              <option key={s}>{s}</option>
            ))}
          </select>
        </label>
        <label>
          Phone number
          <input value={form.phone} onChange={(e) => update("phone", e.target.value)} required />
        </label>
        <button type="submit">Submit</button>
      </form>

      {message && <p className="message">{message}</p>}

      <h2>Stored applications</h2>
      <table>
        <thead>
          <tr>
            <th>ID</th>
            <th>Name</th>
            <th>Roll number</th>
            <th>Society</th>
            <th>Phone</th>
            <th></th>
          </tr>
        </thead>
        <tbody>
          {records.map((r) => (
            <tr key={r.id}>
              <td>{r.id}</td>
              <td>{r.full_name}</td>
              <td>{r.roll_number}</td>
              <td>{r.society}</td>
              <td>{r.phone}</td>
              <td>
                <button onClick={() => remove(r.id)}>Delete{user.role !== "admin" && " (admin only)"}</button>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
