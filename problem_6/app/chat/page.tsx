"use client";

import { useEffect, useRef, useState, type FormEvent } from "react";
import { useRouter } from "next/navigation";
import { ApiError, sendChat, type ChatResponse, type SourceCitation } from "../../lib/api";
import { clearSession, getProfile, getToken, type UserProfile } from "../../lib/auth";

type Message = {
  id: number;
  role: "user" | "assistant";
  text: string;
  response?: ChatResponse;
};

function roleLabel(role: string) {
  return role.replaceAll("_", " ");
}

function matterLabels(matters: string[]) {
  if (matters.length === 0) return ["No matter assignments"];
  if (matters.includes("*")) return ["All matters (*)"];
  return matters;
}

// Shows the answer text, turning **bold** markdown from the LLM into <strong>.
function AnswerText({ text }: { text: string }) {
  return (
    <p>
      {text.split(/(\*\*[^*]+\*\*)/g).map((part, index) =>
        part.startsWith("**") && part.endsWith("**") && part.length > 4
          ? <strong key={index}>{part.slice(2, -2)}</strong>
          : part
      )}
    </p>
  );
}

export default function ChatPage() {
  const router = useRouter();
  const [profile, setProfile] = useState<UserProfile | null>(null);
  const [messages, setMessages] = useState<Message[]>([]);
  const [question, setQuestion] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const listRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const token = getToken();
    const savedProfile = getProfile();
    if (!token || !savedProfile) {
      router.replace("/login");
      return;
    }
    setProfile(savedProfile);
  }, [router]);

  useEffect(() => {
    listRef.current?.scrollTo({ top: listRef.current.scrollHeight, behavior: "smooth" });
  }, [messages, loading]);

  function logout() {
    clearSession();
    router.push("/login");
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const text = question.trim();
    if (!text || loading) return;

    const token = getToken();
    if (!token) {
      router.replace("/login");
      return;
    }

    setMessages((current) => [
      ...current,
      { id: Date.now(), role: "user", text },
    ]);
    setQuestion("");
    setLoading(true);
    setError("");

    try {
      const response = await sendChat(token, text);
      setMessages((current) => [
        ...current,
        {
          id: Date.now() + 1,
          role: "assistant",
          text: response.answer,
          response,
        },
      ]);
    } catch (err) {
      if (err instanceof ApiError && err.status === 401) {
        logout();
        return;
      }
      setError(err instanceof Error ? err.message : "Unable to process your question");
    } finally {
      setLoading(false);
    }
  }

  if (!profile) {
    return <main className="loading-shell">Loading CounselBot...</main>;
  }

  return (
    <main className="chat-shell">
      <aside className="sidebar">
        <div className="sidebar-brand">
          <div className="brand-mark small">C</div>
          <div>
            <strong>CounselBot</strong>
            <span>Veridian Legal Hub</span>
          </div>
        </div>

        <div className="profile-card">
          <div className="profile-heading">
            <span className="avatar large" aria-hidden="true">
              {profile.display_name.charAt(0)}
            </span>
            <div>
              <strong>{profile.display_name}</strong>
              <span>{profile.username}</span>
            </div>
          </div>
          <div className="profile-detail">
            <span>Role</span>
            <div className="badge-row">
              <span className="role-badge">{roleLabel(profile.role)}</span>
            </div>
          </div>
          <div className="profile-detail">
            <span>Accessible collections</span>
            <div className="badge-row">
              {profile.collections.map((collection) => (
                <span className="collection-badge" key={collection}>{collection}</span>
              ))}
            </div>
          </div>
          <div className="profile-detail">
            <span>Matter assignments</span>
            <div className="badge-row">
              {matterLabels(profile.matters).map((matter) => (
                <span className="matter-badge" key={matter}>{matter}</span>
              ))}
            </div>
          </div>
        </div>

        <button className="logout-button" type="button" onClick={logout}>
          Sign out
        </button>
      </aside>

      <section className="conversation">
        <header className="chat-header">
          <div>
            <p className="eyebrow">Legal assistant</p>
            <h1>Ask CounselBot</h1>
          </div>
          <span className="secure-badge">Server-side access control</span>
        </header>

        <div className="message-list" aria-live="polite" ref={listRef}>
          {messages.length === 0 && (
            <div className="empty-state">
              <div className="brand-mark">C</div>
              <h2>How can I help?</h2>
              <p>Ask about documents or structured contract and litigation registers.</p>
            </div>
          )}

          {messages.map((message) => (
            <div className={`message ${message.role}`} key={message.id}>
              {message.role === "assistant" && (
                <div className="bot-avatar" aria-hidden="true">C</div>
              )}
              <div className="message-body">
                {message.response && (
                  <div className="message-meta">
                    <span className="retrieval-badge">
                      {message.response.retrieval_type === "sql_rag" ? "SQL RAG" : "Hybrid RAG"}
                    </span>
                    {message.response.access_status !== "ok" && (
                      <span className={`status-badge ${message.response.access_status}`}>
                        {message.response.access_status === "role_restricted"
                          ? "Role restricted"
                          : "No accessible results"}
                      </span>
                    )}
                  </div>
                )}
                {message.role === "assistant" ? <AnswerText text={message.text} /> : <p>{message.text}</p>}
                {message.response?.sources && message.response.sources.length > 0 && (
                  <div className="sources">
                    <span>Sources</span>
                    {message.response.sources.map((source: SourceCitation, index) => (
                      <div className="source-card" key={`${source.source_document}-${source.section_title}-${index}`}>
                        <strong>{source.source_document}</strong>
                        <span>{source.section_title}</span>
                        <small>{source.collection}</small>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </div>
          ))}

          {loading && (
            <div className="message assistant">
              <div className="bot-avatar" aria-hidden="true">C</div>
              <div className="typing"><span></span><span></span><span></span></div>
            </div>
          )}
          {error && <p className="chat-error" role="alert">{error}</p>}
        </div>

        <form className="composer" onSubmit={handleSubmit}>
          <input
            value={question}
            onChange={(event) => setQuestion(event.target.value)}
            placeholder="Ask a question..."
            aria-label="Question"
            disabled={loading}
          />
          <button type="submit" disabled={loading || !question.trim()} aria-label="Send question">
            Send
          </button>
        </form>
      </section>
    </main>
  );
}
