import React, { useState } from 'react';
import { ShieldAlert, LogIn, Sparkles } from 'lucide-react';
import { useAuth } from '../context/AuthContext';

export default function Login({ onToggleRegister }) {
  const { login } = useAuth();
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!email || !password) return;
    
    setError('');
    setLoading(true);
    try {
      await login(email, password);
    } catch (err) {
      setError(err.message || 'Incorrect email or password.');
    } finally {
      setLoading(false);
    }
  };

  // Helper shortcut login
  const handleQuickLogin = async (quickEmail, quickPassword) => {
    setError('');
    setLoading(true);
    try {
      await login(quickEmail, quickPassword);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center bg-slate-950 text-slate-100 premium-gradient-bg p-4">
      <div className="w-full max-w-md glass-card p-8 space-y-6">
        {/* Brand */}
        <div className="flex flex-col items-center text-center">
          <div className="bg-brand-600 text-white p-3 rounded-2xl shadow-xl shadow-brand-500/20 mb-3">
            <ShieldAlert size={28} className="rotate-180" />
          </div>
          <h2 className="font-bold text-2xl tracking-tight text-slate-100">
            Antigravity Knowledge AI
          </h2>
          <p className="text-xs text-slate-400 font-medium uppercase tracking-widest mt-1">
            Knowledge Space Management Platform
          </p>
        </div>

        {error && (
          <div className="bg-red-500/10 border border-red-500/20 text-red-400 px-4 py-3 rounded-xl text-xs">
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label className="block text-xs font-semibold text-slate-400 mb-1.5 uppercase tracking-wider">Email Address</label>
            <input
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="e.g. user@domain.com"
              className="w-full px-4 py-3 bg-slate-950/60 border border-slate-800 rounded-xl text-sm text-slate-100"
              required
            />
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-400 mb-1.5 uppercase tracking-wider">Password</label>
            <input
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="••••••••"
              className="w-full px-4 py-3 bg-slate-950/60 border border-slate-800 rounded-xl text-sm text-slate-100"
              required
            />
          </div>

          <button
            type="submit"
            disabled={loading}
            className="w-full py-3 bg-brand-600 hover:bg-brand-700 text-white font-semibold rounded-xl shadow-lg shadow-brand-500/20 text-sm transition-all flex items-center justify-center gap-2"
          >
            {loading ? 'Authenticating...' : (
              <>
                <LogIn size={16} />
                Sign In
              </>
            )}
          </button>
        </form>

        {/* Quick Testing logins */}
        <div className="border-t border-slate-800/80 pt-5 space-y-3">
          <span className="block text-[10px] uppercase font-bold tracking-widest text-slate-500 text-center">
            Testing Account Shortcuts
          </span>
          <div className="grid grid-cols-2 gap-2">
            <button
              onClick={() => handleQuickLogin('admin@enterprise.ai', 'admin123')}
              className="px-2 py-2 bg-slate-900 hover:bg-slate-800 text-xs rounded-lg font-bold border border-slate-800 transition-colors"
            >
              ADMIN
            </button>
            <button
              onClick={() => handleQuickLogin('user@enterprise.ai', 'user123')}
              className="px-2 py-2 bg-slate-900 hover:bg-slate-800 text-xs rounded-lg font-bold border border-slate-800 transition-colors"
            >
              USER
            </button>
          </div>
        </div>

        <div className="text-center text-xs text-slate-400">
          Don't have an account?{' '}
          <button
            onClick={onToggleRegister}
            className="text-brand-400 hover:underline font-semibold"
          >
            Register here
          </button>
        </div>
      </div>
    </div>
  );
}
