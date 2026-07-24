import React, { useState } from 'react';
import { AuthProvider, useAuth } from './context/AuthContext';
import { ThemeProvider } from './context/ThemeContext';
import Sidebar from './components/Sidebar';
import Header from './components/Header';
import Dashboard from './pages/Dashboard';
import Documents from './pages/Documents';
import RAGChat from './pages/RAGChat';
import Login from './pages/Login';
import Register from './pages/Register';

function AppContent() {
  const { token, loading } = useAuth();
  const [currentPage, setCurrentPage] = useState('dashboard');
  const [isRegistering, setIsRegistering] = useState(false);

  if (loading) {
    return (
      <div className="min-h-screen bg-slate-950 flex flex-col items-center justify-center text-slate-400">
        <div className="h-10 w-10 border-4 border-brand-500 border-t-transparent rounded-full animate-spin mb-4"></div>
        <span className="text-sm font-semibold tracking-wider animate-pulse">Initializing Security Gateway...</span>
      </div>
    );
  }

  // Handle Unauthenticated State
  if (!token) {
    if (isRegistering) {
      return <Register onToggleLogin={() => setIsRegistering(false)} />;
    }
    return <Login onToggleRegister={() => setIsRegistering(true)} />;
  }

  // Handle Authenticated Navigation
  const renderPage = () => {
    switch (currentPage) {
      case 'dashboard':
        return <Dashboard />;
      case 'documents':
        return <Documents />;
      case 'rag-chat':
        return <RAGChat />;
      default:
        return <Dashboard />;
    }
  };

  const getPageTitle = () => {
    switch (currentPage) {
      case 'dashboard':
        return 'System Performance Analytics';
      case 'documents':
        return 'Knowledge Space Index';
      case 'rag-chat':
        return 'Knowledge Discovery Engine';
      default:
        return 'Knowledge Management Dashboard';
    }
  };

  return (
    <div className="flex h-screen overflow-hidden bg-slate-50 dark:bg-slate-950 text-slate-900 dark:text-slate-100 font-sans transition-colors duration-200">
      <Sidebar currentPage={currentPage} setCurrentPage={setCurrentPage} />
      
      <div className="flex-1 flex flex-col overflow-hidden">
        <Header title={getPageTitle()} />
        <main className="flex-1 overflow-y-auto">
          {renderPage()}
        </main>
      </div>
    </div>
  );
}

export default function App() {
  return (
    <AuthProvider>
      <ThemeProvider>
        <AppContent />
      </ThemeProvider>
    </AuthProvider>
  );
}
