import { useState, type FormEvent } from "react";
import { useNavigate } from "react-router-dom";
import { toast } from "sonner";
import { Button } from "@/components/ui/Button";
import { Dialog } from "@/components/ui/Dialog";
import { Field, Input } from "@/components/ui/Form";
import { api } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { formatBytes, formatDate, plural } from "@/lib/format";
import { queryClient, useAction, useApi } from "@/lib/queries";
import type { Dashboard, User } from "@/lib/types";
import { Section } from "./Section";

export function AccountTab({ user }: { user: User }) {
  const dashboard = useApi<Dashboard>(["dashboard"], "/dashboard");
  const stats = dashboard.data?.stats;
  return (
    <>
      <Section title="Profile" description={`Member since ${formatDate(user.created_at)}`}>
        <Profile user={user} />
      </Section>
      <Section title="Storage" description="The PDFs that you uploaded.">
        <p className="text-2xl font-semibold tracking-tight">
          {stats ? formatBytes(stats.storage_bytes) : "…"}
        </p>
        {stats && <p className="text-sm text-muted">{plural(stats.papers, "paper")}</p>}
      </Section>
      <Section
        title="Delete account"
        description="Deletes your account and everything in it: papers, notes, conversations and reviews."
      >
        <DeleteAccount user={user} />
      </Section>
    </>
  );
}

function Profile({ user }: { user: User }) {
  const [name, setName] = useState(user.full_name ?? "");
  const [email, setEmail] = useState(user.email);
  const [password, setPassword] = useState("");
  const emailChanged = email.trim().toLowerCase() !== user.email.toLowerCase();
  const changed = emailChanged || name.trim() !== (user.full_name ?? "");
  const save = useAction(
    () =>
      api.patch("/users/me", {
        full_name: name.trim() || null,
        ...(emailChanged && {
          email: email.trim(),
          current_password: password || undefined,
        }),
      }),
    {
      touches: ["me"],
      success: "Profile saved",
      onSuccess: () => setPassword(""),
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
      <Field label="Name">
        {(props) => (
          <Input
            {...props}
            autoComplete="name"
            maxLength={255}
            value={name}
            onChange={(e) => setName(e.target.value)}
          />
        )}
      </Field>
      <Field label="Email">
        {(props) => (
          <Input
            {...props}
            type="email"
            autoComplete="email"
            required
            value={email}
            onChange={(e) => setEmail(e.target.value)}
          />
        )}
      </Field>
      {emailChanged && user.has_password && (
        <Field label="Current password" hint="Needed to change the email address.">
          {(props) => (
            <Input
              {...props}
              type="password"
              autoComplete="current-password"
              required
              value={password}
              onChange={(e) => setPassword(e.target.value)}
            />
          )}
        </Field>
      )}
      <Button type="submit" variant="primary" busy={save.isPending} disabled={!changed}>
        Save profile
      </Button>
    </form>
  );
}

function DeleteAccount({ user }: { user: User }) {
  const navigate = useNavigate();
  const [open, setOpen] = useState(false);
  const [password, setPassword] = useState("");
  const [word, setWord] = useState("");
  const remove = useAction(
    () =>
      api.delete("/users/me", {
        data: { password: user.has_password ? password : null, confirm: "DELETE" },
      }),
    {
      onSuccess: () => {
        useAuth.getState().signOut();
        queryClient.clear();
        toast.success("Your account was deleted");
        void navigate("/", { replace: true });
      },
    },
  );
  return (
    <>
      <Button variant="danger" onClick={() => setOpen(true)}>
        Delete account
      </Button>
      <Dialog
        open={open}
        onOpenChange={setOpen}
        title="Delete your account?"
        description="All your papers, notes, conversations and reviews are deleted at once. This cannot be undone."
      >
        <form
          className="space-y-4"
          onSubmit={(e: FormEvent) => {
            e.preventDefault();
            remove.mutate();
          }}
        >
          {user.has_password && (
            <Field label="Password">
              {(props) => (
                <Input
                  {...props}
                  type="password"
                  autoComplete="current-password"
                  required
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                />
              )}
            </Field>
          )}
          <Field label="Type DELETE to confirm">
            {(props) => (
              <Input
                {...props}
                autoComplete="off"
                value={word}
                onChange={(e) => setWord(e.target.value)}
              />
            )}
          </Field>
          <div className="flex justify-end gap-2">
            <Button onClick={() => setOpen(false)}>Cancel</Button>
            <Button
              type="submit"
              variant="danger"
              busy={remove.isPending}
              disabled={word !== "DELETE"}
            >
              Delete account
            </Button>
          </div>
        </form>
      </Dialog>
    </>
  );
}
