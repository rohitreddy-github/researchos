import { Bell, LogOut, Menu as MenuIcon, Search, Settings, Upload } from "lucide-react";
import { useState, type FormEvent } from "react";
import { Link, useNavigate } from "react-router-dom";
import { cn } from "@/lib/cn";
import { timeAgo } from "@/lib/format";
import { isProcessing, useAiStatus, useJobs, useMe } from "@/lib/queries";
import { signOut } from "@/lib/session";
import { useUploads } from "@/lib/uploads";
import { Button, IconButton } from "../ui/Button";
import { Input } from "../ui/Form";
import { Progress } from "../ui/Layout";
import { Menu, MenuItem, MenuLabel, MenuSeparator } from "../ui/Menu";
import { Avatar } from "./Sidebar";

export function Topbar({ onMenu }: { onMenu: () => void }) {
  const navigate = useNavigate();
  const me = useMe();
  const [query, setQuery] = useState("");
  const openUpload = useUploads((s) => s.setOpen);

  const search = (event: FormEvent) => {
    event.preventDefault();
    if (query.trim()) void navigate(`/search?q=${encodeURIComponent(query.trim())}`);
  };

  return (
    <header className="sticky top-0 z-30 flex h-14 items-center gap-2 border-b bg-canvas/90 px-3 backdrop-blur sm:gap-3 sm:px-6">
      <IconButton label="Open navigation" className="md:hidden" onClick={onMenu}>
        <MenuIcon className="size-5" />
      </IconButton>
      <form role="search" onSubmit={search} className="relative max-w-xl flex-1">
        <Search
          aria-hidden
          className="pointer-events-none absolute left-3 top-2.5 size-4 text-muted"
        />
        <Input
          type="search"
          aria-label="Search your papers"
          placeholder="Search inside your papers"
          className="h-9 bg-card pl-9"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
        />
      </form>
      <div className="ml-auto flex items-center gap-1">
        <AiStatusLink />
        <Button
          variant="primary"
          size="sm"
          className="max-sm:px-2"
          aria-label="Upload papers"
          onClick={() => openUpload(true)}
        >
          <Upload aria-hidden className="size-4" />
          <span className="max-sm:hidden">Upload</span>
        </Button>
        <Notifications />
        <Menu
          trigger={
            <button type="button" aria-label="Your account" className="rounded-full p-1">
              <Avatar name={me.data?.full_name ?? me.data?.email ?? ""} />
            </button>
          }
        >
          <MenuLabel>{me.data?.email}</MenuLabel>
          <MenuItem onSelect={() => void navigate("/settings")}>
            <Settings /> Settings
          </MenuItem>
          <MenuSeparator />
          <MenuItem onSelect={() => void signOut()}>
            <LogOut /> Sign out
          </MenuItem>
        </Menu>
      </div>
    </header>
  );
}

function AiStatusLink() {
  const status = useAiStatus();
  if (!status.data) return null;
  const { available, model } = status.data;
  return (
    <Link
      to="/settings?tab=ai"
      title={
        available
          ? `Answers are written by ${model} and checked against your papers`
          : "No AI model is connected. Answers quote your papers directly."
      }
      className="flex items-center gap-2 rounded-lg px-2.5 py-1.5 text-[13px] text-muted hover:bg-card hover:text-ink max-lg:hidden"
    >
      <span
        aria-hidden
        className={cn("size-2 rounded-full", available ? "bg-success" : "bg-warning")}
      />
      {available ? "AI connected" : "Quotes only"}
    </Link>
  );
}

/** Papers being processed, and those that failed. */
function Notifications() {
  const navigate = useNavigate();
  const jobs = useJobs();
  const running = jobs.data?.filter((j) => isProcessing(j.status)) ?? [];
  const failed = jobs.data?.filter((j) => j.status === "Failed") ?? [];
  const recent = (jobs.data ?? []).filter((j) => j.status === "Ready").slice(0, 4);
  const count = running.length + failed.length;

  return (
    <Menu
      className="w-80"
      trigger={
        <button
          type="button"
          aria-label={count ? `Notifications, ${count} need attention` : "Notifications"}
          title="Notifications"
          className="relative flex size-9 items-center justify-center rounded-lg text-muted hover:bg-card hover:text-ink"
        >
          <Bell className="size-[18px]" />
          {count > 0 && (
            <span
              aria-hidden
              className={cn(
                "absolute right-1 top-1 flex h-4 min-w-4 items-center justify-center rounded-full px-1 text-[10px] font-semibold text-white",
                failed.length ? "bg-danger" : "bg-primary",
              )}
            >
              {count}
            </span>
          )}
        </button>
      }
    >
      {count + recent.length === 0 && <MenuLabel>Nothing to report yet.</MenuLabel>}
      {[...running, ...failed, ...recent].slice(0, 8).map((job) => (
        <MenuItem
          key={job.job_id}
          onSelect={() => void navigate(`/papers/${job.paper_id}`)}
        >
          <span className="min-w-0 flex-1">
            <span className="line-clamp-2">{job.title}</span>
            {isProcessing(job.status) ? (
              <span className="mt-1.5 block">
                <span className="mb-1 block text-[13px] text-muted">{job.stage}</span>
                <Progress value={job.progress} label={`Processing ${job.title}`} />
              </span>
            ) : (
              <span
                className={cn(
                  "block text-[13px]",
                  job.status === "Failed" ? "text-danger-text" : "text-muted",
                )}
              >
                {job.status === "Failed"
                  ? job.error
                  : `Ready ${timeAgo(job.finished_at ?? job.created_at)}`}
              </span>
            )}
          </span>
        </MenuItem>
      ))}
      <MenuSeparator />
      <MenuItem onSelect={() => void navigate("/processing")}>Show all processing</MenuItem>
    </Menu>
  );
}
