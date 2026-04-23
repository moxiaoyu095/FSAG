import { Link, useLocation } from "react-router-dom";

interface HeaderProps {
  darkMode: boolean;
  toggleDarkMode: () => void;
}

export default function Header({ darkMode, toggleDarkMode }: HeaderProps) {
  const location = useLocation();

  return (
    <header className="sticky top-0 z-30 backdrop-blur-md bg-apple-gray-50/80 dark:bg-apple-gray-950/80 border-b border-apple-gray-200 dark:border-apple-gray-800">
      <div className="max-w-7xl mx-auto px-6 py-4 flex items-center justify-between gap-4">
        <Link to="/" className="flex flex-col gap-1">
                            <span className="text-xs uppercase tracking-wider gradient-text dark:gradient-text-dark">
                                FSAG
                            </span>
                            <span className="text-lg font-bold gradient-text dark:gradient-text-dark">Investability Lab</span>
                        </Link>

        <div className="flex items-center gap-6">
          <nav className="flex items-center gap-6">
            <Link
              to="/"
              className={`font-medium transition-colors ${location.pathname === "/" ? "text-apple-blue" : "text-apple-gray-600 dark:text-apple-gray-400 hover:text-apple-gray-900 dark:hover:text-apple-gray-100"}`}
            >
              Dashboard
            </Link>
            <Link
              to="/news"
              className={`font-medium transition-colors ${location.pathname === "/news" ? "text-apple-blue" : "text-apple-gray-600 dark:text-apple-gray-400 hover:text-apple-gray-900 dark:hover:text-apple-gray-100"}`}
            >
              快讯
            </Link>
            <span className="text-apple-gray-500 dark:text-apple-gray-500 text-xs">Quantified public-data screening</span>
          </nav>

          {/* 主题切换按钮 */}
          <button 
            onClick={toggleDarkMode} 
            className="p-2 rounded-full bg-apple-gray-200 dark:bg-apple-gray-800 hover:bg-apple-gray-300 dark:hover:bg-apple-gray-700 transition-colors"
            aria-label="切换主题"
          >
            {darkMode ? (
              <svg xmlns="http://www.w3.org/2000/svg" className="h-5 w-5 text-apple-gray-600 dark:text-apple-gray-300" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 3v1m0 16v1m9-9h-1M4 12H3m15.364 6.364l-.707-.707M6.343 6.343l-.707-.707m12.728 0l-.707.707M6.343 17.657l-.707.707M16 12a4 4 0 11-8 0 4 4 0 018 0z" />
              </svg>
            ) : (
              <svg xmlns="http://www.w3.org/2000/svg" className="h-5 w-5 text-apple-gray-600 dark:text-apple-gray-300" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M20.354 15.354A9 9 0 018.646 3.646 9.003 9.003 0 0012 21a9.003 9.003 0 008.354-5.646z" />
              </svg>
            )}
          </button>
        </div>
      </div>
    </header>
  );
}
