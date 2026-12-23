import { Navigate, Route, Routes } from "react-router";
import { useAuth } from "./auth/AuthContext";
import { AppShell } from "./components/AppShell";
import { AnalysisPage } from "./pages/AnalysisPage";
import { Globe3DPage } from "./pages/Globe3DPage";
import { HanoiCityPage } from "./pages/HanoiCityPage";
import { HanoiLivePage } from "./pages/HanoiLivePage";
import { AuthPage } from "./pages/AuthPage";
import { AdminPage } from "./pages/AdminPage";
import { DashboardPage } from "./pages/DashboardPage";
import { NetworkPage } from "./pages/NetworkPage";
import { NotFoundPage } from "./pages/NotFoundPage";
import { RunDetailPage } from "./pages/RunDetailPage";
import { RunsPage } from "./pages/RunsPage";
import { ScenarioDetailPage } from "./pages/ScenarioDetailPage";
import { ScenarioEditorPage } from "./pages/ScenarioEditorPage";
import { ScenariosPage } from "./pages/ScenariosPage";
import { LoadingScreen } from "./components/Ui";

function ProtectedRoutes() {
  const { user, ready } = useAuth();
  if (!ready) return <LoadingScreen label="Đang khôi phục phiên đăng nhập…" />;
  if (!user) return <Navigate to="/login" replace />;
  return <AppShell />;
}

function AdminOnly() {
  const { user } = useAuth();
  return user?.role === "admin" ? <AdminPage /> : <Navigate to="/" replace />;
}

export function App() {
  const { user } = useAuth();
  return (
    <Routes>
      <Route
        path="/login"
        element={user ? <Navigate to="/" replace /> : <AuthPage mode="login" />}
      />
      <Route
        path="/register"
        element={user ? <Navigate to="/" replace /> : <AuthPage mode="register" />}
      />
      <Route element={<ProtectedRoutes />}>
        <Route index element={<DashboardPage />} />
        <Route path="/network" element={<NetworkPage />} />
        <Route path="/scenarios" element={<ScenariosPage />} />
        <Route path="/scenarios/new" element={<ScenarioEditorPage />} />
        <Route path="/scenarios/:id" element={<ScenarioDetailPage />} />
        <Route path="/scenarios/:id/edit" element={<ScenarioEditorPage />} />
        <Route path="/runs" element={<RunsPage />} />
        <Route path="/runs/:id" element={<RunDetailPage />} />
        <Route path="/analysis" element={<AnalysisPage />} />
        <Route path="/globe3d" element={<Globe3DPage />} />
        <Route path="/hanoi3d" element={<HanoiCityPage />} />
        <Route path="/hanoi-live" element={<HanoiLivePage />} />
        <Route path="/admin/users" element={<AdminOnly />} />
        <Route path="*" element={<NotFoundPage />} />
      </Route>
    </Routes>
  );
}
