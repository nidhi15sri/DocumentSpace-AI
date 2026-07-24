import React, { useState } from 'react';
import { ShieldAlert, UserPlus } from 'lucide-react';
import { useAuth } from '../context/AuthContext';

export default function Register({ onToggleLogin }) {
  const { register } = useAuth();
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [role, setRole] = useState('user'); // Default role
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!email || !password) return;

    setError('');
    setSuccess('');
    setLoading(true);
    try {
      await register(email, password, role);
      setSuccess('Account created successfully! Redirecting to login...');
      setTimeout(() => {
        onToggleLogin();
      }, 1500);
    } catch (err) {
      setError(err.message || 'Registration failed.');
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
            Create AI Platform Account
          </h2>
          <p className="text-xs text-slate-400 font-medium uppercase tracking-widest mt-1">
            Knowledge Space Base
          </p>
        </div>

        {error && (
          <div className="bg-red-500/10 border border-red-500/20 text-red-400 px-4 py-3 rounded-xl text-xs">
            {error}
          </div>
        )}

        {success && (
          <div className="bg-emerald-500/10 border border-emerald-500/20 text-emerald-400 px-4 py-3 rounded-xl text-xs">
            {success}
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label className="block text-xs font-semibold text-slate-400 mb-1.5 uppercase tracking-wider">Email Address</label>
            <input
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="e.g. yourname@domain.com"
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

          <div>
            <label className="block text-xs font-semibold text-slate-400 mb-1.5 uppercase tracking-wider">Authorized Role</label>
            <select
              value={role}
              onChange={(e) => setRole(e.target.value)}
              className="w-full px-4 py-3 bg-slate-950/60 border border-slate-800 rounded-xl text-sm text-slate-100 uppercase font-semibold text-slate-300"
            >
              <option value="user">User (View, Search, QA)</option>
              <option value="admin">Admin (All rights, permanent purge, edit category)</option>
            </select>
          </div>

          <button
            type="submit"
            disabled={loading}
            className="w-full py-3 bg-brand-600 hover:bg-brand-700 text-white font-semibold rounded-xl shadow-lg shadow-brand-500/20 text-sm transition-all flex items-center justify-center gap-2"
          >
            {loading ? 'Registering...' : (
              <>
                <UserPlus size={16} />
                Register Account
              </>
            )}
          </button>
        </form>

        <div className="text-center text-xs text-slate-400">
          Already have an account?{' '}
          <button
            onClick={onToggleLogin}
            className="text-brand-400 hover:underline font-semibold"
          >
            Sign in here
          </button>
        </div>
      </div>
    </div>
  );
}
