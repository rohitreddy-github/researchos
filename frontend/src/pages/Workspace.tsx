import { useTitle } from "@/lib/hooks";
import { PageHeader, Tabs } from "@/components/ui/Layout";
import { useUrlState } from "@/lib/useUrlState";
import { BookmarksTab } from "./workspace/BookmarksTab";
import { NotesTab } from "./workspace/NotesTab";
import { ProjectsTab } from "./workspace/ProjectsTab";
import { ReadingTab } from "./workspace/ReadingTab";

export default function Workspace() {
  useTitle("Workspace");
  const [url, setUrl] = useUrlState();
  return (
    <>
      <PageHeader
        title="Workspace"
        description="Projects, notes, bookmarks and what to read next."
      />
      <Tabs
        value={url.tab ?? "projects"}
        onChange={(tab) => setUrl({ tab: tab === "projects" ? null : tab })}
        tabs={[
          { id: "projects", label: "Projects", content: <ProjectsTab /> },
          { id: "notes", label: "Notes", content: <NotesTab /> },
          { id: "reading", label: "Reading list", content: <ReadingTab /> },
          { id: "bookmarks", label: "Bookmarks", content: <BookmarksTab /> },
        ]}
      />
    </>
  );
}
