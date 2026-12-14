import { LogOut, Monitor, Moon, Sun } from "lucide-react";
import { Link, NavLink } from "react-router-dom";
import { cn } from "@/lib/cn";
import { useMe } from "@/lib/queries";
import { signOut } from "@/lib/session";
import { useTheme, type Theme } from "@/lib/theme";
import { ADMIN_ITEM, NAVIGATION } from "./navigation";
import { Wordmark } from "./Wordmark";

/** `compact` hides the labels on medium screens; a drawer always shows them. */
export function Sidebar({
  compact,
  onNavigate,
}: {
  compact?: boolean;
  onNavigate?: () => void;
}) {
  const me = useMe();
  const groups = me.data?.role === "admin" ? [...NAVIGATION, [ADMIN_ITEM]] : NAVIGATION;
  const text = compact ? "hidden lg:inline" : "";

  return (
    <div className="flex h-full flex-col">
      <Link
        to="/dashboard"
        onClick={onNavigate}
        aria-label="ResearchOS dashboard"
        className={cn("flex h-14 shrink-0 items-center px-4", compact && "md:max-lg:px-5")}
      >
        <Wordmark textClassName={text} />
      </Link>

      <nav aria-label="Main" className="flex-1 space-y-5 overflow-y-auto px-3 py-3">
        {groups.map((group) => (
          <ul key={group[0].to} className="space-y-0.5">
            {group.map(({ to, label, icon: Icon }) => (
              <li key={to}>
                <NavLink
                  to={to}
                  onClick={onNavigate}
                  title={label}
                  className={({ isActive }) =>
                    cn(
                      "flex items-center gap-3 rounded-lg px-3 py-2 text-sm font-medium transition-colors",
                      compact && "md:max-lg:justify-center md:max-lg:px-0",
                      isActive
                        ? "bg-primary-soft text-primary-text"
                        : "text-muted hover:bg-card hover:text-ink",
                    )
                  }
                >
                  <Icon aria-hidden className="size-[18px] shrink-0" strokeWidth={1.8} />
                  <span className={text}>{label}</span>
                </NavLink>
              </li>
            ))}
          </ul>
        ))}
      </nav>

      <div className="space-y-2 border-t p-3">
        <ThemeToggle className={compact ? "md:max-lg:flex-col" : ""} />
        <div className={cn("flex items-center gap-1", compact && "md:max-lg:flex-col")}>
          <Link
            to="/settings"
            onClick={onNavigate}
            className="flex min-w-0 flex-1 items-center gap-2.5 rounded-lg px-2 py-1.5 hover:bg-card"
          >
            <Avatar name={me.data?.full_name ?? me.data?.email ?? ""} />
            <span className={cn("truncate text-sm font-medium", text)}>
              {me.data?.full_name ?? me.data?.email}
            </span>
          </Link>
          <button
            type="button"
            aria-label="Sign out"
            title="Sign out"
            onClick={() => void signOut()}
            className="rounded-lg p-2 text-muted hover:bg-card hover:text-ink"
          >
            <LogOut className="size-4" />
          </button>
        </div>
      </div>
    </div>
  );
}

export function Avatar({ name }: { name: string }) {
  const initials = name
    .split(/[\s@.]+/)
    .slice(0, 2)
    .map((part) => part[0]?.toUpperCase())
    .join("");
  return (
    <span
      aria-hidden
      className="flex size-7 shrink-0 items-center justify-center rounded-full bg-primary text-[11px] font-semibold text-white"
    >
      {initials}
    </span>
  );
}

const THEMES: { id: Theme; label: string; icon: typeof Sun }[] = [
  { id: "light", label: "Light theme", icon: Sun },
  { id: "system", label: "Same theme as the system", icon: Monitor },
  { id: "dark", label: "Dark theme", icon: Moon },
];

function ThemeToggle({ className }: { className?: string }) {
  const { theme, setTheme } = useTheme();
  return (
    <div
      role="group"
      aria-label="Theme"
      className={cn("flex rounded-lg bg-card p-1", className)}
    >
      {THEMES.map(({ id, label, icon: Icon }) => (
        <button
          key={id}
          type="button"
          aria-label={label}
          title={label}
          aria-pressed={theme === id}
          onClick={() => setTheme(id)}
          className={cn(
            "flex flex-1 justify-center rounded-md p-1.5 text-muted hover:text-ink",
            theme === id && "bg-canvas text-ink shadow-sm dark:bg-line",
          )}
        >
          <Icon className="size-4" />
        </button>
      ))}
    </div>
  );
}
