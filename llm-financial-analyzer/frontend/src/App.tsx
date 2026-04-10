import { BrowserRouter, Routes, Route } from "react-router-dom";
import DashboardPage from "./pages/DashboardPage";
import AnalysisPage from "./pages/AnalysisPage";
import PromptPage from "./pages/PromptPage";

const style = `
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body { background: #1e1e2e; color: #cdd6f4; font-family: "Segoe UI", system-ui, sans-serif; font-size: 14px; }
  a { color: #89b4fa; text-decoration: none; }
  ::-webkit-scrollbar { width: 6px; }
  ::-webkit-scrollbar-track { background: #1e1e2e; }
  ::-webkit-scrollbar-thumb { background: #45475a; border-radius: 3px; }
`;

export default function App() {
  return (
    <>
      <style>{style}</style>
      <BrowserRouter>
        <Routes>
          <Route path="/" element={<DashboardPage />} />
          <Route path="/analysis/:symbol" element={<AnalysisPage />} />
          <Route path="/prompt" element={<PromptPage />} />
        </Routes>
      </BrowserRouter>
    </>
  );
}
