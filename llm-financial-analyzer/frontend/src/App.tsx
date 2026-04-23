import { lazy, Suspense, useCallback, useState, useEffect } from "react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import ErrorBoundary from "./components/common/ErrorBoundary";

const LoginPage = lazy(() => import("./pages/LoginPage"));
const AnalysisPage = lazy(() => import("./pages/AnalysisPage"));
const DashboardPage = lazy(() => import("./pages/DashboardPage"));
const NewsPage = lazy(() => import("./pages/NewsPage"));

export default function App() {
  const [token, setToken] = useState<string | null>(() => sessionStorage.getItem("auth_token"));
  const [darkMode, setDarkMode] = useState<boolean>(() => {
    const savedMode = localStorage.getItem('darkMode');
    return savedMode ? JSON.parse(savedMode) : true;
  });

  useEffect(() => {
    if (darkMode) {
      document.documentElement.classList.add('dark');
    } else {
      document.documentElement.classList.remove('dark');
    }
    localStorage.setItem('darkMode', JSON.stringify(darkMode));
  }, [darkMode]);

  const handleAuth = useCallback((t: string) => {
    sessionStorage.setItem("auth_token", t);
    setToken(t);
  }, []);

  const toggleDarkMode = () => {
    setDarkMode(!darkMode);
  };

  return (
    <div className={`min-h-screen bg-white dark:bg-gradient-to-b from-apple-gray-950 to-apple-gray-900 transition-colors duration-300`}>
      <BrowserRouter>
        <Suspense fallback={<div className="text-apple-gray-500 text-center mt-20">Loading...</div>}>
          <Routes>
            {token ? (
              <>
                <Route path="/" element={<ErrorBoundary name="Dashboard"><DashboardPage darkMode={darkMode} toggleDarkMode={toggleDarkMode} /></ErrorBoundary>} />
                <Route path="/analysis/:symbol" element={<ErrorBoundary name="Analysis"><AnalysisPage darkMode={darkMode} toggleDarkMode={toggleDarkMode} /></ErrorBoundary>} />
                <Route path="/news" element={<ErrorBoundary name="News"><NewsPage darkMode={darkMode} toggleDarkMode={toggleDarkMode} /></ErrorBoundary>} />
                <Route path="*" element={<Navigate to="/" replace />} />
              </>
            ) : (
              <>
                <Route path="/login" element={<ErrorBoundary name="Login"><LoginPage onAuth={handleAuth} darkMode={darkMode} toggleDarkMode={toggleDarkMode} /></ErrorBoundary>} />
                <Route path="*" element={<Navigate to="/login" replace />} />
              </>
            )}
          </Routes>
        </Suspense>
      </BrowserRouter>
    </div>
  );
}
