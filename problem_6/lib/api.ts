"use client";

import type { UserProfile } from "./auth";

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export type LoginResponse = {
  access_token: string;
  token_type: string;
  user: UserProfile;
};

export type SourceCitation = {
  source_document: string;
  section_title: string;
  collection: string;
};

export type ChatResponse = {
  answer: string;
  sources: SourceCitation[];
  retrieval_type: "hybrid_rag" | "sql_rag";
  role: string;
  access_status: "ok" | "role_restricted" | "no_accessible_results";
};

export class ApiError extends Error {
  constructor(public status: number, message: string) {
    super(message);
  }
}

async function parseError(response: Response, fallback: string): Promise<never> {
  let detail = fallback;
  try {
    const body = await response.json();
    if (typeof body.detail === "string") detail = body.detail;
  } catch {
    // Keep the fallback message.
  }
  throw new ApiError(response.status, detail);
}

export async function login(username: string, password: string): Promise<LoginResponse> {
  const response = await fetch(`${API_URL}/login`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ username, password }),
  });
  if (!response.ok) await parseError(response, "Login failed");
  return response.json();
}

export async function getMe(token: string): Promise<UserProfile> {
  const response = await fetch(`${API_URL}/me`, {
    headers: { Authorization: `Bearer ${token}` },
  });
  if (!response.ok) await parseError(response, "Unable to load your profile");
  return response.json();
}

export async function sendChat(token: string, question: string): Promise<ChatResponse> {
  const response = await fetch(`${API_URL}/chat`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${token}`,
    },
    body: JSON.stringify({ question }),
  });
  if (!response.ok) await parseError(response, "Unable to process your question");
  return response.json();
}
