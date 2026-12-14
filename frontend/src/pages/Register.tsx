import { zodResolver } from "@hookform/resolvers/zod";
import { useState } from "react";
import { useForm } from "react-hook-form";
import { Link, Navigate } from "react-router-dom";
import { z } from "zod";
import { AccountPage, FormError } from "@/components/AccountPage";
import { GoogleSignIn } from "@/components/GoogleSignIn";
import { Button } from "@/components/ui/Button";
import { Field, Input } from "@/components/ui/Form";
import { api, errorMessage } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { useTitle } from "@/lib/hooks";
import { passwordLogin } from "@/lib/session";

const schema = z.object({
  name: z.string().trim().max(255),
  email: z.email("Enter an email address, such as ada@example.com"),
  password: z
    .string()
    .min(8, "Use at least 8 characters")
    .max(72, "Use at most 72 characters"),
});

export default function Register() {
  useTitle("Create an account");
  const signedIn = useAuth((s) => s.accessToken !== null);
  const [failure, setFailure] = useState<string | null>(null);
  const { register, handleSubmit, formState } = useForm({ resolver: zodResolver(schema) });

  if (signedIn) return <Navigate to="/dashboard" replace />;

  const submit = handleSubmit(async ({ name, email, password }) => {
    setFailure(null);
    try {
      await api.post("/auth/register", { email, password, full_name: name || null });
      await passwordLogin(email, password);
    } catch (error) {
      setFailure(errorMessage(error));
    }
  });

  return (
    <AccountPage
      title="Create an account"
      intro="Your papers and notes are only visible to you."
      footer={
        <>
          Already registered?{" "}
          <Link to="/login" className="font-medium text-primary-text hover:underline">
            Sign in
          </Link>
        </>
      }
    >
      <GoogleSignIn onError={setFailure} />
      <form onSubmit={(e) => void submit(e)} noValidate className="space-y-4">
        <FormError message={failure} />
        <Field label="Name (optional)" error={formState.errors.name?.message}>
          {(props) => <Input autoComplete="name" {...props} {...register("name")} />}
        </Field>
        <Field label="Email" error={formState.errors.email?.message}>
          {(props) => (
            <Input type="email" autoComplete="email" {...props} {...register("email")} />
          )}
        </Field>
        <Field
          label="Password"
          hint="At least 8 characters"
          error={formState.errors.password?.message}
        >
          {(props) => (
            <Input
              type="password"
              autoComplete="new-password"
              {...props}
              {...register("password")}
            />
          )}
        </Field>
        <Button
          type="submit"
          variant="primary"
          className="w-full"
          busy={formState.isSubmitting}
        >
          Create account
        </Button>
      </form>
    </AccountPage>
  );
}
