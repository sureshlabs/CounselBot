"use client";

export type UserProfile = {
  username: string;
  display_name: string;
  role: string;
  collections: string[];
  matters: string[];
};

const TOKEN_KEY = "counselbot_token";
const PROFILE_KEY = "counselbot_profile";

export function getToken(): string | null {
  return localStorage.getItem(TOKEN_KEY);
}

export function setSession(token: string, profile: UserProfile) {
  localStorage.setItem(TOKEN_KEY, token);
  localStorage.setItem(PROFILE_KEY, JSON.stringify(profile));
}

export function getProfile(): UserProfile | null {
  const value = localStorage.getItem(PROFILE_KEY);
  if (!value) return null;
  try {
    return JSON.parse(value) as UserProfile;
  } catch {
    return null;
  }
}

export function clearSession() {
  localStorage.removeItem(TOKEN_KEY);
  localStorage.removeItem(PROFILE_KEY);
}
