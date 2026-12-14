import { Link } from "react-router-dom";
import { AccountPage } from "@/components/AccountPage";
import { useTitle } from "@/lib/hooks";

/** There is no mail server, so this says how a reset really works. */
export default function ForgotPassword() {
  useTitle("Reset your password");
  return (
    <AccountPage
      title="Reset your password"
      footer={
        <Link to="/login" className="font-medium text-primary-text hover:underline">
          Back to sign in
        </Link>
      }
    >
      <div className="space-y-4">
        <p>
          This installation does not send email, so a password can only be reset by the
          person who runs the server. Ask them to run:
        </p>
        <pre className="overflow-x-auto rounded-lg bg-card p-3 font-mono text-[13px]">
          docker compose exec backend \{"\n"}
          {"  "}python -m app.cli reset-password you@example.com
        </pre>
        <p className="text-muted">
          They will type a new password for you and all your sessions will be signed out.
          You can choose your own password afterwards in the settings.
        </p>
      </div>
    </AccountPage>
  );
}
