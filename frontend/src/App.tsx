import { Compass } from "lucide-react";
import { BrowserRouter, Link, Route, Routes } from "react-router-dom";

import { EmptyState } from "@/components/common/EmptyState";
import { AppLayout } from "@/components/layout/AppLayout";
import { ScrollToTop } from "@/components/ScrollToTop";
import { Button } from "@/components/ui/button";
import { DashboardPage } from "@/pages/DashboardPage";
import { FindingDetailPage } from "@/pages/FindingDetailPage";
import { FindingsPage } from "@/pages/FindingsPage";
import { SettingsPage } from "@/pages/SettingsPage";

function NotFoundPage() {
  return (
    <EmptyState
      icon={Compass}
      title="Página no encontrada"
      description="La ruta solicitada no existe en el panel de Threat Triage."
      action={
        <Button asChild variant="outline" size="sm">
          <Link to="/">Volver al dashboard</Link>
        </Button>
      }
    />
  );
}

export default function App() {
  return (
    <BrowserRouter>
      <ScrollToTop />
      <Routes>
        <Route element={<AppLayout />}>
          <Route index element={<DashboardPage />} />
          <Route path="findings" element={<FindingsPage />} />
          <Route path="findings/:findingId" element={<FindingDetailPage />} />
          <Route path="settings" element={<SettingsPage />} />
          <Route path="*" element={<NotFoundPage />} />
        </Route>
      </Routes>
    </BrowserRouter>
  );
}
