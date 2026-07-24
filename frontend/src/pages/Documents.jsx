import React, { useState, useEffect } from 'react';
import { FileText, Trash, RefreshCw, Layers } from 'lucide-react';
import { api } from '../services/api';
import { useAuth } from '../context/AuthContext';
import DocumentUpload from '../components/DocumentUpload';
import DocumentList from '../components/DocumentList';

export default function Documents() {
  const { token, user } = useAuth();
  
  // Navigation Tabs: 'active' or 'deleted'
  const [activeTab, setActiveTab] = useState('active');
  const [documents, setDocuments] = useState([]);
  const [deletedDocuments, setDeletedDocuments] = useState([]);
  
  const [categoryFilter, setCategoryFilter] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  const [categories, setCategories] = useState([]);
  const [newDeptName, setNewDeptName] = useState('');

  const fetchCategories = async () => {
    try {
      const data = await api.getDepartments(token);
      setCategories(data);
    } catch (err) {
      console.error('Failed to fetch departments:', err);
    }
  };

  useEffect(() => {
    fetchCategories();
  }, []);

  const fetchDocuments = async () => {
    setLoading(true);
    setError(null);
    try {
      if (activeTab === 'active') {
        const data = await api.getDocuments(token, categoryFilter);
        setDocuments(data);
      } else {
        const data = await api.getDeletedDocuments(token);
        setDeletedDocuments(data);
      }
    } catch (err) {
      setError(err.message || 'Failed to fetch documents.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchDocuments();
  }, [activeTab, categoryFilter]);

  const handleRestore = async (docId) => {
    try {
      await api.restoreDocument(token, docId);
      fetchDocuments();
    } catch (err) {
      alert(err.message || 'Failed to restore document.');
    }
  };

  const handlePurge = async (docId) => {
    if (window.confirm("WARNING: Are you sure you want to PERMANENTLY delete this document? This cannot be undone.")) {
      try {
        await api.deleteDocument(token, docId, true);
        fetchDocuments();
      } catch (err) {
        alert(err.message || 'Failed to purge document.');
      }
    }
  };

  const handleCreateDepartment = async (e) => {
    e.preventDefault();
    if (!newDeptName.trim()) return;
    try {
      await api.createDepartment(token, newDeptName);
      setNewDeptName('');
      fetchCategories();
    } catch (err) {
      alert(err.message || 'Failed to create department.');
    }
  };

  const handleDeleteDepartment = async (name) => {
    if (window.confirm(`Are you sure you want to delete the department "${name}"? Documents in this department will remain but the department will be removed from the options.`)) {
      try {
        await api.deleteDepartment(token, name);
        fetchCategories();
      } catch (err) {
        alert(err.message || 'Failed to delete department.');
      }
    }
  };

  const isAdmin = user?.role === 'admin';

  return (
    <div className="p-8 space-y-8 premium-gradient-bg min-h-screen">
      {/* Upload Panel */}
      {activeTab === 'active' && (
        <div className="glass-card p-6">
          <h3 className="font-bold text-base text-slate-800 dark:text-slate-200 mb-4 flex items-center gap-2">
            <FileText size={18} className="text-brand-500" />
            Ingest Document Resources
          </h3>
          <DocumentUpload onUploadSuccess={fetchDocuments} />
        </div>
      )}
      {/* Admin Departments Management Panel */}
      {isAdmin && activeTab === 'active' && (
        <div className="glass-card p-6">
          <h3 className="font-bold text-base text-slate-800 dark:text-slate-200 mb-4 flex items-center gap-2">
            <Layers size={18} className="text-brand-500" />
            Manage Departments
          </h3>
          <form onSubmit={handleCreateDepartment} className="flex gap-2 max-w-md mb-4">
            <input
              type="text"
              placeholder="e.g. Recruiting, Engineering, Quality"
              value={newDeptName}
              onChange={(e) => setNewDeptName(e.target.value)}
              className="flex-1 px-4 py-2 border border-slate-200 dark:border-slate-800 bg-white/50 dark:bg-slate-950 rounded-xl text-sm"
              required
            />
            <button
              type="submit"
              className="px-4 py-2 bg-brand-600 hover:bg-brand-700 text-white font-semibold rounded-xl text-sm transition-all"
            >
              Add Department
            </button>
          </form>
          
          <div className="flex flex-wrap gap-2">
            {categories.map((cat) => (
              <span
                key={cat}
                className="flex items-center gap-1.5 px-3 py-1.5 bg-slate-100 dark:bg-slate-800 rounded-xl text-xs font-semibold uppercase tracking-wider text-slate-700 dark:text-slate-300"
              >
                {cat}
                <button
                  type="button"
                  onClick={() => handleDeleteDepartment(cat)}
                  className="text-red-500 hover:text-red-700 font-bold ml-1"
                  title="Remove Department"
                >
                  &times;
                </button>
              </span>
            ))}
          </div>
        </div>
      )}

      {/* Tabs & Filters bar */}
      <div className="flex flex-col sm:flex-row items-center justify-between gap-4">
        {/* Tabs */}
        <div className="flex border border-slate-200 dark:border-slate-800 p-1.5 rounded-xl bg-white/40 dark:bg-slate-900/40 backdrop-blur-sm">
          <button
            onClick={() => setActiveTab('active')}
            className={`px-4 py-2 rounded-lg text-xs font-bold uppercase tracking-wider transition-all ${
              activeTab === 'active'
                ? 'bg-brand-600 text-white shadow-sm'
                : 'text-slate-500 hover:text-brand-500'
            }`}
          >
            Active Index
          </button>
          
          {isAdmin && (
            <button
              onClick={() => setActiveTab('deleted')}
              className={`px-4 py-2 rounded-lg text-xs font-bold uppercase tracking-wider transition-all ${
                activeTab === 'deleted'
                  ? 'bg-brand-600 text-white shadow-sm'
                  : 'text-slate-500 hover:text-brand-500'
              }`}
            >
              Recycle Bin
            </button>
          )}
        </div>

        {/* Filters */}
        {activeTab === 'active' && (
          <div className="flex items-center gap-2">
            <Layers size={14} className="text-slate-400" />
            <select
              value={categoryFilter}
              onChange={(e) => setCategoryFilter(e.target.value)}
              className="px-3 py-2 text-xs border border-slate-200 dark:border-slate-800 bg-white/50 dark:bg-slate-950 rounded-xl font-semibold uppercase tracking-wider text-slate-600 dark:text-slate-300"
            >
              <option value="">All Departments</option>
              {categories.map((cat) => (
                <option key={cat} value={cat}>{cat}</option>
              ))}
            </select>
          </div>
        )}
      </div>

      {/* Main List display */}
      <div className="relative">
        {loading ? (
          <div className="flex items-center justify-center py-12 text-slate-500">
            <RefreshCw size={24} className="animate-spin" />
            <span className="ml-3 font-semibold text-sm">Querying metadata catalogs...</span>
          </div>
        ) : error ? (
          <div className="p-4 bg-red-500/10 border border-red-500/20 text-red-500 rounded-2xl">
            {error}
          </div>
        ) : activeTab === 'active' ? (
          <DocumentList documents={documents} onActionSuccess={fetchDocuments} categories={categories} />
        ) : (
          /* Recycle bin list for soft deleted items */
          <div className="overflow-hidden border border-slate-200 dark:border-slate-800 rounded-2xl bg-white/40 dark:bg-slate-900/40 backdrop-blur-sm">
            <table className="min-w-full divide-y divide-slate-200 dark:divide-slate-800 text-left text-sm">
              <thead className="bg-slate-100/60 dark:bg-slate-900/60 font-semibold text-slate-700 dark:text-slate-300">
                <tr>
                  <th className="px-6 py-4">Filename</th>
                  <th className="px-6 py-4">Category</th>
                  <th className="px-6 py-4">Deleted At</th>
                  <th className="px-6 py-4 text-right">Lifecycle Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-200 dark:divide-slate-800">
                {deletedDocuments.length === 0 ? (
                  <tr>
                    <td colSpan="4" className="px-6 py-12 text-center text-slate-500 dark:text-slate-400">
                      Recycle Bin is empty. No soft-deleted documents found.
                    </td>
                  </tr>
                ) : (
                  deletedDocuments.map((doc) => (
                    <tr key={doc.id} className="hover:bg-slate-50/50 dark:hover:bg-slate-800/20 transition-colors">
                      <td className="px-6 py-4">
                        <div className="flex items-center gap-3">
                          <FileText className="text-slate-400" size={18} />
                          <span className="font-semibold text-slate-800 dark:text-slate-200">
                            {doc.name}
                          </span>
                        </div>
                      </td>
                      <td className="px-6 py-4">
                        <span className="px-2.5 py-0.5 rounded-full text-xs font-semibold bg-slate-100 text-slate-600 dark:bg-slate-800 dark:text-slate-400 uppercase tracking-wider">
                          {doc.category}
                        </span>
                      </td>
                      <td className="px-6 py-4 text-slate-500 dark:text-slate-400 text-xs">
                        {new Date(doc.updated_at).toLocaleString()}
                      </td>
                      <td className="px-6 py-4 text-right">
                        <div className="flex items-center justify-end gap-2">
                          <button
                            onClick={() => handleRestore(doc.id)}
                            className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-bold text-emerald-600 dark:text-emerald-400 hover:bg-emerald-500/10 transition-colors border border-emerald-500/15"
                          >
                            <RefreshCw size={13} />
                            Restore
                          </button>
                          
                          <button
                            onClick={() => handlePurge(doc.id)}
                            className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-bold text-red-600 dark:text-red-400 hover:bg-red-500/10 transition-colors border border-red-500/15"
                          >
                            <Trash size={13} />
                            Purge
                          </button>
                        </div>
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
