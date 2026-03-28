import { Route, Routes } from "react-router-dom";
import Layout from "./components/Layout";
import Dashboard from "./pages/Dashboard";
import Reviews from "./pages/Reviews";
import Repositories from "./pages/Repositories";
import Rulesets from "./pages/Rulesets";
import AnalyticsPage from "./pages/AnalyticsPage";
import Settings from "./pages/Settings";

export default function App() {
  return (
    <Layout>
      <Routes>
        <Route path="/" element={<Dashboard />} />
        <Route path="/reviews" element={<Reviews />} />
        <Route path="/repositories" element={<Repositories />} />
        <Route path="/rulesets" element={<Rulesets />} />
        <Route path="/analytics" element={<AnalyticsPage />} />
        <Route path="/settings" element={<Settings />} />
      </Routes>
    </Layout>
  );
}
