"use client";

import { useEffect, useState, type FormEvent } from "react";
import { useRouter } from "next/navigation";
import { getMe, login } from "../../lib/api";
import { getToken, setSession } from "../../lib/auth";

const demoAccounts = [
  { username: "gc.sharma", displayName: "General Counsel", role: "general_counsel", matters: "*" },
  { username: "adv.rao", displayName: "Corporate Counsel - Falcon", role: "corporate_counsel", matters: "MTR-017" },
  { username: "adv.nair", displayName: "Corporate Counsel - Meridian", role: "corporate_counsel", matters: "MTR-031" },
  { username: "adv.khan", displayName: "Litigation Counsel", role: "litigation_counsel", matters: "MTR-031, MTR-044" },
  { username: "adv.iyer", displayName: "Litigation Counsel", role: "litigation_counsel", matters: "MTR-044" },
  { username: "comp.deshpande", displayName: "Compliance Officer - Harbor", role: "compliance_officer", matters: "MTR-023" },
  { username: "comp.bose", displayName: "Compliance Officer", role: "compliance_officer", matters: "No matters" },
  { username: "para.sneha", displayName: "Paralegal", role: "paralegal", matters: "MTR-017" },
];

export default function LoginPage() {
  const router = useRouter();
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    if (getToken()) router.replace("/chat");
  }, [router]);

  async function authenticate(selectedUsername: string, selectedPassword: string) {
    setLoading(true);
    setError("");
    try {
      const result = await login(selectedUsername, selectedPassword);
      const profile = await getMe(result.access_token);
      setSession(result.access_token, profile);
      router.push("/chat");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Login failed");
    } finally {
      setLoading(false);
    }
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!username.trim() || !password) {
      setError("Enter your username and password.");
      return;
    }
    await authenticate(username.trim(), password);
  }

  return (
    <main className="login-shell">
      <section className="login-card" aria-label="CounselBot login">
        <div className="brand-block">
          <div className="brand-mark">C</div>
          <div>
            <p className="eyebrow">Veridian Legal Hub</p>
            <h1>CounselBot</h1>
          </div>
        </div>

        <form className="login-form" onSubmit={handleSubmit}>
          <label htmlFor="username">Username</label>
          <input
            id="username"
            value={username}
            onChange={(event) => setUsername(event.target.value)}
            placeholder="Enter your username"
            autoComplete="username"
          />

          <label htmlFor="password">Password</label>
          <input
            id="password"
            type="password"
            value={password}
            onChange={(event) => setPassword(event.target.value)}
            autoComplete="current-password"
          />

          {error && <p className="form-error" role="alert">{error}</p>}

          <button className="primary-button" type="submit" disabled={loading}>
            {loading ? "Signing in..." : "Sign in"}
          </button>
        </form>

        <div className="demo-heading">
          <span>Demo accounts</span>
        </div>
        <div className="demo-grid">
          {demoAccounts.map((account) => (
            <div className="demo-account" key={account.username}>
              <span className="avatar" aria-hidden="true">
                {account.displayName.charAt(0)}
              </span>
              <span className="account-copy">
                <strong>{account.username}</strong>
                <span>{account.displayName}</span>
                <small>{account.role} · Matters: {account.matters}</small>
              </span>
            </div>
          ))}
        </div>
      </section>
    </main>
  );
}
