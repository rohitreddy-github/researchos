import { lazy, Suspense } from "react";
import { Navigate, Route, Routes } from "react-router-dom";
import { AppShell } from "./components/layout/AppShell";

const Landing = lazy(() => import("./pages/Landing"));
const Login = lazy(() => import("./pages/Login"));
const Register = lazy(() => import("./pages/Register"));
const ForgotPassword = lazy(() => import("./pages/ForgotPassword"));
const Dashboard = lazy(() => import("./pages/Dashboard"));
const Library = lazy(() => import("./pages/Library"));
const Processing = lazy(() => import("./pages/Processing"));
const PaperDetails = lazy(() => import("./pages/PaperDetails"));
const Collections = lazy(() => import("./pages/Collections"));
const CollectionDetails = lazy(() => import("./pages/CollectionDetails"));
const Search = lazy(() => import("./pages/Search"));
const Chat = lazy(() => import("./pages/Chat"));
const Compare = lazy(() => import("./pages/Compare"));
const ComparisonDetails = lazy(() => import("./pages/ComparisonDetails"));
const Reviews = lazy(() => import("./pages/Reviews"));
const ReviewDetails = lazy(() => import("./pages/ReviewDetails"));
const Intelligence = lazy(() => import("./pages/Intelligence"));
const IntelligenceReport = lazy(() => import("./pages/IntelligenceReport"));
const GapDetails = lazy(() => import("./pages/GapDetails"));
const KnowledgeGraph = lazy(() => import("./pages/KnowledgeGraph"));
const CitationExplorer = lazy(() => import("./pages/CitationExplorer"));
const Workspace = lazy(() => import("./pages/Workspace"));
const ProjectDetails = lazy(() => import("./pages/ProjectDetails"));
const NoteEditor = lazy(() => import("./pages/NoteEditor"));
const Analytics = lazy(() => import("./pages/Analytics"));
const Settings = lazy(() => import("./pages/Settings"));
const Admin = lazy(() => import("./pages/Admin"));
const NotFound = lazy(() => import("./pages/NotFound"));

export function App() {
  return (
    <Suspense fallback={null}>
      <Routes>
        <Route path="/" element={<Landing />} />
        <Route path="/login" element={<Login />} />
        <Route path="/register" element={<Register />} />
        <Route path="/forgot-password" element={<ForgotPassword />} />
        <Route element={<AppShell />}>
          <Route path="/dashboard" element={<Dashboard />} />
          <Route path="/library" element={<Library />} />
          <Route path="/processing" element={<Processing />} />
          <Route path="/papers/:id" element={<PaperDetails />} />
          <Route path="/collections" element={<Collections />} />
          <Route path="/collections/:id" element={<CollectionDetails />} />
          <Route path="/search" element={<Search />} />
          <Route path="/chat/:id?" element={<Chat />} />
          <Route path="/compare" element={<Compare />} />
          <Route path="/compare/:id" element={<ComparisonDetails />} />
          <Route path="/reviews" element={<Reviews />} />
          <Route path="/reviews/:id" element={<ReviewDetails />} />
          <Route path="/intelligence" element={<Intelligence />} />
          <Route path="/intelligence/:id" element={<IntelligenceReport />} />
          <Route path="/intelligence/gaps/:id" element={<GapDetails />} />
          <Route path="/graph" element={<KnowledgeGraph />} />
          <Route path="/citations" element={<CitationExplorer />} />
          <Route path="/workspace" element={<Workspace />} />
          <Route path="/workspace/projects/:id" element={<ProjectDetails />} />
          <Route path="/workspace/notes/:id" element={<NoteEditor />} />
          <Route path="/analytics" element={<Analytics />} />
          <Route path="/settings" element={<Settings />} />
          <Route path="/admin" element={<Admin />} />
          <Route path="/profile" element={<Navigate to="/settings" replace />} />
          <Route path="*" element={<NotFound />} />
        </Route>
      </Routes>
    </Suspense>
  );
}
