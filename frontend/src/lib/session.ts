import { api } from "./api";
import { useAuth } from "./auth";
import { queryClient } from "./queries";

export async function signOut(): Promise<void> {
  const { refreshToken, signOut: forget } = useAuth.getState();
  // Best effort: the user is signed out here even when the server cannot be reached.
  if (refreshToken) {
    await api.post("/auth/logout", { refresh_token: refreshToken }).catch(() => {});
  }
  forget();
  queryClient.clear();
}

export async function signInWith(
  request: Promise<{ data: { access_token: string; refresh_token: string } }>,
): Promise<void> {
  const { data } = await request;
  queryClient.clear();
  useAuth.getState().signIn(data.access_token, data.refresh_token);
}

/** The API expects an OAuth2 form, where the username is the email address. */
export const passwordLogin = (email: string, password: string) =>
  signInWith(api.post("/auth/login", new URLSearchParams({ username: email, password })));
