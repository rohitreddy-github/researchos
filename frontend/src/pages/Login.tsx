import { zodResolver } from "@hookform/resolvers/zod";
import { useState } from "react";
import { useForm } from "react-hook-form";
import { Link, Navigate, useLocation } from "react-router-dom";
import { z } from "zod";
import { AccountPage, FormError } from "@/components/AccountPage";
import { GoogleSignIn } from "@/components/GoogleSignIn";
import { Button } from "@/components/ui/Button";
import { Field, Input } from "@/components/ui/Form";
import { errorMessage } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { useTitle } from "@/lib/hooks";
import { passwordLogin } from "@/lib/session";

const schema = z.object({
  email: z.email("Enter an email address, such as ada@example.com"),
  password: z.string().min(1, "Enter your password"),
});

export default function Login() {
  useTitle("Sign in");
  const signedIn = useAuth((s) => s.accessToken !== null);
  const from = (useLocation().state as { from?: string } | null)?.from;
  const [failure, setFailure] = useState<string | null>(null);
  const { register, handleSubmit, formState } = useForm({ resolver: zodResolver(schema) });

  if (signedIn) return <Navigate to={from ?? "/dashboard"} replace />;

  const submit = handleSubmit(async ({ email, password }) => {
    setFailure(null);
    await passwordLogin(email, password).catch((error) => setFailure(errorMessage(error)));
  });

  return (
    <AccountPage
      title="Sign in"
      footer={
        <>
          New here?{" "}
          <Link to="/register" className="font-medium text-primary-text hover:underline">
            Create an account
          </Link>
        </>
      }
    >
      <GoogleSignIn onError={setFailure} />
      <form onSubmit={(e) => void submit(e)} noValidate className="space-y-4">
        <FormError message={failure} />
        <Field label="Email" error={formState.errors.email?.message}>
          {(props) => (
            <Input type="email" autoComplete="email" {...props} {...register("email")} />
          )}
        </Field>
        <Field label="Password" error={formState.errors.password?.message}>
          {(props) => (
            <Input
              type="password"
              autoComplete="current-password"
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
          Sign in
        </Button>
        <p className="text-center text-sm">
          <Link to="/forgot-password" className="text-muted hover:text-ink hover:underline">
            Forgot your password?
          </Link>
        </p>
      </form>
    </AccountPage>
  );
}
