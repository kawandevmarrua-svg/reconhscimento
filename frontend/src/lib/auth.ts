import Cookies from "js-cookie";
import { authApi } from "./api";
import type { TokenResponse, User } from "@/types";

const TOKEN_KEY = "access_token";
const USER_KEY = "current_user";

export async function login(email: string, password: string): Promise<User> {
  const { data } = await authApi.login(email, password);
  const token: TokenResponse = data;

  Cookies.set(TOKEN_KEY, token.access_token, {
    expires: token.expires_in / 86400, // convert seconds to days
    secure: process.env.NODE_ENV === "production",
    sameSite: "strict",
  });

  const { data: user } = await authApi.me();
  localStorage.setItem(USER_KEY, JSON.stringify(user));
  return user;
}

export function logout(): void {
  Cookies.remove(TOKEN_KEY);
  localStorage.removeItem(USER_KEY);
}

export function getToken(): string | undefined {
  return Cookies.get(TOKEN_KEY);
}

export function getUser(): User | null {
  if (typeof window === "undefined") return null;
  try {
    const raw = localStorage.getItem(USER_KEY);
    return raw ? JSON.parse(raw) : null;
  } catch {
    return null;
  }
}

export function isAuthenticated(): boolean {
  return !!getToken();
}
