import { create } from "zustand";
import { persist } from "zustand/middleware";

interface AuthState {
  accessToken: string | null;
  refreshToken: string | null;
  signIn: (accessToken: string, refreshToken: string) => void;
  signOut: () => void;
}

export const useAuth = create<AuthState>()(
  persist(
    (set) => ({
      accessToken: null,
      refreshToken: null,
      signIn: (accessToken, refreshToken) => set({ accessToken, refreshToken }),
      signOut: () => set({ accessToken: null, refreshToken: null }),
    }),
    { name: "researchos-auth" },
  ),
);

// Signing out (or refreshing the token) in one tab applies to the others.
window.addEventListener("storage", (event) => {
  if (event.key === "researchos-auth") void useAuth.persist.rehydrate();
});
