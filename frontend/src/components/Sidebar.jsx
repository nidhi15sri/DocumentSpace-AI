import React from 'react';
import { LayoutDashboard, FileText, MessageSquare, ShieldAlert, LogOut } from 'lucide-react';
import { useAuth } from '../context/AuthContext';

export default function Sidebar({ currentPage, setCurrentPage }) {
  const { user, logout } = useAuth();
  
  const menuItems = [
    { id: 'dashboard', label: 'Dashboard', icon: LayoutDashboard },
    { id: 'documents', label: 'Documents', icon: FileText },
    { id: 'rag-chat', label: 'Knowledge Chat', icon: MessageSquare },
  ];

  return (
    <aside className="w-64 border-r border-slate-200/50 dark:border-slate-800/50 glass-panel h-screen flex flex-col justify-between p-6">
      <div>
        {/* Brand logo */}
        <div className="flex items-center gap-3 mb-8">
          <div className="bg-brand-600 text-white p-2 rounded-xl shadow-lg shadow-brand-500/30">
            <ShieldAlert size={22} className="rotate-180" />
          </div>
          <div>
            <h1 className="font-bold text-lg leading-tight tracking-tight text-slate-800 dark:text-slate-100">
              Antigravity
            </h1>
            <span className="text-xs text-slate-500 dark:text-slate-400 font-medium uppercase tracking-widest">
              Knowledge AI
            </span>
          </div>
        </div>

        {/* Menu Links */}
        <nav className="space-y-1">
          {menuItems.map((item) => {
            const Icon = item.icon;
            const isActive = currentPage === item.id;
            return (
              <button
                key={item.id}
                onClick={() => setCurrentPage(item.id)}
                className={`w-full flex items-center gap-3 px-4 py-3 rounded-xl text-sm font-medium transition-all duration-200 ${
                  isActive
                    ? 'bg-brand-600 text-white shadow-md shadow-brand-500/20'
                    : 'text-slate-600 hover:text-brand-600 hover:bg-slate-100 dark:text-slate-400 dark:hover:text-brand-400 dark:hover:bg-slate-900/60'
                }`}
              >
                <Icon size={18} />
                {item.label}
              </button>
            );
          })}
        </nav>
      </div>

      {/* User Info & Logout */}
      <div className="border-t border-slate-200/50 dark:border-slate-800/50 pt-4">
        <div className="flex flex-col mb-4">
          <span className="text-sm font-semibold truncate text-slate-800 dark:text-slate-200">
            {user?.email}
          </span>
          <span className="text-xs text-slate-500 capitalize bg-slate-100 dark:bg-slate-800 self-start px-2 py-0.5 rounded-full mt-1">
            {user?.role}
          </span>
        </div>
        <button
          onClick={logout}
          className="w-full flex items-center gap-3 px-4 py-2.5 rounded-xl text-sm font-medium text-red-600 dark:text-red-400 hover:bg-red-50 dark:hover:bg-red-950/20 transition-all duration-200"
        >
          <LogOut size={16} />
          Logout
        </button>
      </div>
    </aside>
  );
}
