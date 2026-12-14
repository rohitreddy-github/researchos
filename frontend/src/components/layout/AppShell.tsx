import { useQueryClient } from "@tanstack/react-query";
import { Suspense, useEffect, useRef, useState } from "react";
import { Navigate, Outlet, useLocation } from "react-router-dom";
import { toast } from "sonner";
import { useAuth } from "@/lib/auth";
import { DEMO, REPOSITORY } from "@/lib/demo";
import { useJobs, useMe } from "@/lib/queries";
import { useTheme } from "@/lib/theme";
import type { PaperStatus } from "@/lib/types";
import { ErrorBoundary } from "../ErrorBoundary";
import { PdfViewer } from "../PdfViewer";
import { UploadDialog } from "../UploadDialog";
import { Drawer } from "../ui/Dialog";
import { SkeletonList } from "../ui/Feedback";
import { Sidebar } from "./Sidebar";
import { Topbar } from "./Topbar";

/** Everything behind the sign-in: navigation, top bar and the current page. */
export function AppShell() {
  const signedIn = useAuth((s) => s.accessToken !== null);
  const location = useLocation();
  const [drawer, setDrawer] = useState(false);

  if (!signedIn) {
    return (
      <Navigate to="/login" replace state={{ from: location.pathname + location.search }} />
    );
  }
  return (
    <div className="min-h-screen">
      <a
        href="#content"
        className="sr-only focus:not-sr-only focus:fixed focus:left-4 focus:top-3 focus:z-50 focus:rounded-lg focus:bg-primary focus:px-4 focus:py-2 focus:text-white"
      >
        Skip to content
      </a>
      <aside className="fixed inset-y-0 left-0 z-30 hidden w-[68px] border-r md:block lg:w-60">
        <Sidebar compact />
      </aside>
      <Drawer open={drawer} onOpenChange={setDrawer} title="Navigation">
        <Sidebar onNavigate={() => setDrawer(false)} />
      </Drawer>
      <div className="md:pl-[68px] lg:pl-60">
        {DEMO && <DemoNotice />}
        <Topbar onMenu={() => setDrawer(true)} />
        <main id="content" tabIndex={-1} className="outline-none">
          <div
            key={location.pathname.split("/")[1]}
            className="mx-auto max-w-6xl animate-appear px-4 py-7 sm:px-8"
          >
            <ErrorBoundary>
              <Suspense fallback={<SkeletonList />}>
                <Outlet />
              </Suspense>
            </ErrorBoundary>
          </div>
        </main>
      </div>
      <UploadDialog />
      <PdfViewer />
      <JobWatcher />
      <ThemeFromAccount />
    </div>
  );
}

const DemoNotice = () => (
  <p className="border-b bg-primary-soft px-4 py-2 text-center text-[13px]">
    This is a demo with sample papers and prepared answers.{" "}
    <a href={REPOSITORY} className="font-medium text-primary-text hover:underline">
      Run it with your own papers
    </a>
  </p>
);

/** Announces finished papers and refreshes what depends on them. */
function JobWatcher() {
  const client = useQueryClient();
  const jobs = useJobs();
  const previous = useRef<Map<string, PaperStatus> | null>(null);

  useEffect(() => {
    if (!jobs.data) return;
    const before = previous.current;
    previous.current = new Map(jobs.data.map((j) => [j.job_id, j.status]));
    if (!before) return;
    const finished = jobs.data.filter(
      (j) =>
        (j.status === "Ready" || j.status === "Failed") &&
        before.get(j.job_id) !== j.status,
    );
    for (const job of finished.slice(0, 3)) {
      if (job.status === "Ready") {
        toast.success("Paper ready", { id: job.job_id, description: job.title });
      } else {
        toast.error(`Could not process ${job.title}`, {
          id: job.job_id,
          description: job.error ?? undefined,
        });
      }
    }
    if (finished.length) void client.invalidateQueries({ refetchType: "active" });
  }, [jobs.data, client]);
  return null;
}

/** On a new device, start with the theme chosen in the account settings. */
function ThemeFromAccount() {
  const me = useMe();
  const preferred = me.data?.preferences.theme;
  useEffect(() => {
    if (preferred && localStorage.getItem("theme") === null) {
      useTheme.getState().setTheme(preferred);
    }
  }, [preferred]);
  return null;
}
