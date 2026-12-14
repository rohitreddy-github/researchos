import {
  BarChart3,
  BookOpen,
  FileText,
  FolderClosed,
  GitFork,
  LayoutDashboard,
  Lightbulb,
  MessageSquareText,
  Network,
  NotebookPen,
  Columns3,
  Search,
  Settings,
  ShieldCheck,
  type LucideIcon,
} from "lucide-react";

interface NavItem {
  to: string;
  label: string;
  icon: LucideIcon;
}

/** Three groups: the library, what is made from it, and the researcher's own things. */
export const NAVIGATION: NavItem[][] = [
  [
    { to: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
    { to: "/library", label: "Library", icon: BookOpen },
    { to: "/collections", label: "Collections", icon: FolderClosed },
    { to: "/search", label: "Search", icon: Search },
  ],
  [
    { to: "/chat", label: "AI assistant", icon: MessageSquareText },
    { to: "/compare", label: "Compare papers", icon: Columns3 },
    { to: "/reviews", label: "Literature review", icon: FileText },
    { to: "/intelligence", label: "Research intelligence", icon: Lightbulb },
    { to: "/graph", label: "Knowledge graph", icon: Network },
    { to: "/citations", label: "Citation explorer", icon: GitFork },
  ],
  [
    { to: "/workspace", label: "Workspace", icon: NotebookPen },
    { to: "/analytics", label: "Analytics", icon: BarChart3 },
    { to: "/settings", label: "Settings", icon: Settings },
  ],
];

export const ADMIN_ITEM: NavItem = { to: "/admin", label: "Admin", icon: ShieldCheck };
