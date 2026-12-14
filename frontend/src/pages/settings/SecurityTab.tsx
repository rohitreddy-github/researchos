import { useState, type FormEvent } from "react";
import { useNavigate } from "react-router-dom";
import { GoogleButton } from "@/components/GoogleButton";
import { Button } from "@/components/ui/Button";
import { Field, Input } from "@/components/ui/Form";
import { Badge } from "@/components/ui/Layout";
import { api } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { queryClient, useAction, useGoogleClientId } from "@/lib/queries";
import { passwordLogin } from "@/lib/session";
import type { User } from "@/lib/types";
import { Section } from "./Section";

export function SecurityTab({ user }: { user: User }) {
  const navigate = useNavigate();
  const clientId = useGoogleClientId();
  const everywhere = useAction(() => api.post("/auth/logout-all"), {
    onSuccess: () => {
      useAuth.getState().signOut();
      queryClient.clear();
      void navigate("/login", { replace: true });
    },
  });
  const connect = useAction(
    (credential: string) => api.post("/users/me/google", { credential }),
    { touches: ["me"], success: "Google account connected" },
  );
  return (
    <>
      <Section
        title={user.has_password ? "Change password" : "Set a password"}
        description="Changing it signs you out on all other devices."
      >
        <ChangePassword user={user} />
      </Section>
      {(clientId ?? user.google_connected) && (
        <Section title="Google" description="Sign in with your Google account.">
          {user.google_connected ? (
            <Badge tone="success">Connected</Badge>
          ) : (
            clientId && <GoogleButton clientId={clientId} onCredential={connect.mutate} />
          )}
        </Section>
      )}
      <Section
        title="Sign out everywhere"
        description="Ends all sessions, also on this device."
      >
        <Button busy={everywhere.isPending} onClick={() => everywhere.mutate()}>
          Sign out everywhere
        </Button>
      </Section>
    </>
  );
}

function ChangePassword({ user }: { user: User }) {
  const [current, setCurrent] = useState("");
  const [next, setNext] = useState("");
  const save = useAction(
    async () => {
      await api.post("/users/me/password", {
        current_password: user.has_password ? current : null,
        new_password: next,
      });
      // The change ended every session, also this one: start a new one.
      await passwordLogin(user.email, next);
    },
    {
      touches: ["me"],
      success: "Password saved",
      onSuccess: () => {
        setCurrent("");
        setNext("");
      },
    },
  );
  return (
    <form
      className="space-y-4"
      onSubmit={(e: FormEvent) => {
        e.preventDefault();
        save.mutate();
      }}
    >
      {user.has_password && (
        <Field label="Current password">
          {(props) => (
            <Input
              {...props}
              type="password"
              autoComplete="current-password"
              required
              value={current}
              onChange={(e) => setCurrent(e.target.value)}
            />
          )}
        </Field>
      )}
      <Field label="New password" hint="At least 8 characters.">
        {(props) => (
          <Input
            {...props}
            type="password"
            autoComplete="new-password"
            required
            minLength={8}
            value={next}
            onChange={(e) => setNext(e.target.value)}
          />
        )}
      </Field>
      <Button type="submit" variant="primary" busy={save.isPending}>
        Save password
      </Button>
    </form>
  );
}
