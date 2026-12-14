import { useCallback, useMemo } from "react";
import { useSearchParams } from "react-router-dom";

/** Filters live in the address, so a view can be bookmarked and the back button works. */
export function useUrlState() {
  const [params, setParams] = useSearchParams();
  const values = useMemo(
    () => Object.fromEntries(params) as Record<string, string | undefined>,
    [params],
  );
  const set = useCallback(
    (changes: Record<string, string | null>, options?: { replace?: boolean }) =>
      setParams(
        (old) => {
          const next = new URLSearchParams(old);
          for (const [key, value] of Object.entries(changes)) {
            if (value) next.set(key, value);
            else next.delete(key);
          }
          return next;
        },
        { replace: options?.replace ?? true },
      ),
    [setParams],
  );
  return [values, set] as const;
}
