import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { ThemeProvider } from "./context/ThemeContext.jsx";
import { AnalysisProvider } from "./context/AnalysisContext.jsx";
import AppShell from "./components/layout/AppShell.jsx";
import LandingPage from "./pages/LandingPage.jsx";
import UploadPage from "./pages/UploadPage.jsx";
import OverviewPage from "./pages/OverviewPage.jsx";
import TrafficPage from "./pages/TrafficPage.jsx";
import StatusPage from "./pages/StatusPage.jsx";
import ResourcesPage from "./pages/ResourcesPage.jsx";
import UserAgentPage from "./pages/UserAgentPage.jsx";
import LogsExplorerPage from "./pages/LogsExplorerPage.jsx";
import DataQualityPage from "./pages/DataQualityPage.jsx";
import ReportsPage from "./pages/ReportsPage.jsx";

export default function App() {
  return (
    <ThemeProvider>
      <AnalysisProvider>
        <BrowserRouter>
          <Routes>
            <Route element={<AppShell />}>
              <Route path="/" element={<LandingPage />} />
              <Route path="/importer" element={<UploadPage />} />
              <Route path="/tableau-de-bord" element={<OverviewPage />} />
              <Route path="/trafic" element={<TrafficPage />} />
              <Route path="/statuts" element={<StatusPage />} />
              <Route path="/ressources" element={<ResourcesPage />} />
              <Route path="/user-agents" element={<UserAgentPage />} />
              <Route path="/explorateur" element={<LogsExplorerPage />} />
              <Route path="/qualite" element={<DataQualityPage />} />
              <Route path="/rapports" element={<ReportsPage />} />
              <Route path="*" element={<Navigate to="/" replace />} />
            </Route>
          </Routes>
        </BrowserRouter>
      </AnalysisProvider>
    </ThemeProvider>
  );
}
