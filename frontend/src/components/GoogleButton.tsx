import { useEffect, useRef } from "react";
import { useTheme } from "@/lib/theme";

interface GoogleIdentity {
  initialize: (options: {
    client_id: string;
    callback: (response: { credential: string }) => void;
  }) => void;
  renderButton: (host: HTMLElement, options: Record<string, unknown>) => void;
}

declare global {
  interface Window {
    google?: { accounts: { id: GoogleIdentity } };
  }
}

const SCRIPT = "https://accounts.google.com/gsi/client";
let loading: Promise<void> | null = null;

function loadScript(): Promise<void> {
  loading ??= new Promise((resolve, reject) => {
    const script = document.createElement("script");
    script.src = SCRIPT;
    script.async = true;
    script.onload = () => resolve();
    script.onerror = () => {
      loading = null;
      reject(new Error("Google sign-in could not be loaded"));
    };
    document.head.append(script);
  });
  return loading;
}

/** Google's own button. Shown only when the server has a client id. */
export function GoogleButton({
  clientId,
  onCredential,
}: {
  clientId: string;
  onCredential: (credential: string) => void;
}) {
  const host = useRef<HTMLDivElement>(null);
  const callback = useRef(onCredential);
  const dark = useTheme((s) => s.dark);

  useEffect(() => {
    callback.current = onCredential;
  }, [onCredential]);

  useEffect(() => {
    let current = true;
    loadScript()
      .then(() => {
        const google = window.google?.accounts.id;
        if (!current || !google || !host.current) return;
        google.initialize({
          client_id: clientId,
          callback: ({ credential }) => callback.current(credential),
        });
        host.current.replaceChildren();
        google.renderButton(host.current, {
          theme: dark ? "filled_black" : "outline",
          size: "large",
          width: 320,
          text: "continue_with",
        });
      })
      .catch(() => {}); // blocked by the network or an extension: email still works
    return () => {
      current = false;
    };
  }, [clientId, dark]);

  return <div ref={host} className="flex min-h-11 justify-center" />;
}
