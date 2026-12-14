import { api, errorMessage } from "@/lib/api";
import { signInWith } from "@/lib/session";
import { useGoogleClientId } from "@/lib/queries";
import { GoogleButton } from "./GoogleButton";

export function GoogleSignIn({ onError }: { onError: (message: string) => void }) {
  const clientId = useGoogleClientId();
  if (!clientId) return null;
  return (
    <div className="mb-6">
      <GoogleButton
        clientId={clientId}
        onCredential={(credential) =>
          void signInWith(api.post("/auth/google", { credential })).catch((error) =>
            onError(errorMessage(error)),
          )
        }
      />
      <div className="mt-6 flex items-center gap-3 text-sm text-muted">
        <span className="h-px flex-1 bg-line" /> or with email
        <span className="h-px flex-1 bg-line" />
      </div>
    </div>
  );
}
