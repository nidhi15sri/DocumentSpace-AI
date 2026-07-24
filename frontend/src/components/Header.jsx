import React from 'react';
import { Sun, Moon } from 'lucide-react';
import { useTheme } from '../context/ThemeContext';

export default function Header({ title }) {
  const { theme, toggleTheme } = useTheme();

  return (
    <header className="h-16 px-8 border-b border-slate-200/50 dark:border-slate-800/50 glass-panel flex items-center justify-between">
      <h2 className="font-bold text-lg text-slate-800 dark:text-slate-100 tracking-tight">
        {title}
      </h2>

      <div className="flex items-center gap-4">
        {/* Theme Toggle Button */}
        <button
          onClick={toggleTheme}
          className="p-2.5 rounded-xl border border-slate-200 dark:border-slate-800 hover:bg-slate-100 dark:hover:bg-slate-800 transition-colors text-slate-600 dark:text-slate-300"
          aria-label="Toggle Theme"
        >
          {theme === 'dark' ? <Sun size={18} /> : <Moon size={18} />}
        </button>

        <div className="flex items-center gap-2">
          <span className="h-2 w-2 rounded-full bg-emerald-500 animate-pulse"></span>
          <span className="text-xs font-semibold text-slate-500 dark:text-slate-400">
            Node Connected
          </span>
        </div>
      </div>
    </header>
  );
}
