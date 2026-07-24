import React, { useState } from 'react';
import { FileText, Eye, Trash2, Edit3, ArrowRightLeft, Sparkles, RefreshCw, X } from 'lucide-react';
import { api } from '../services/api';
import { useAuth } from '../context/AuthContext';

export default function DocumentList({ documents, onActionSuccess, categories = [] }) {
  const { token, user } = useAuth();
  
  // Modals state
  const [selectedDoc, setSelectedDoc] = useState(null);
  
  // Summary modal state
  const [summaryType, setSummaryType] = useState('general');
  const [focusQuery, setFocusQuery] = useState('');
  const [summaryResult, setSummaryResult] = useState('');
  const [loadingSummary, setLoadingSummary] = useState(false);
  const [showSummaryModal, setShowSummaryModal] = useState(false);

  // Version modal state
  const [v1, setV1] = useState(1);
  const [v2, setV2] = useState(1);
  const [compareResult, setCompareResult] = useState(null);
  const [loadingCompare, setLoadingCompare] = useState(false);
  const [showVersionModal, setShowVersionModal] = useState(false);

  // Category update state
  const [editingCategoryDoc, setEditingCategoryDoc] = useState(null);
  const [newCategory, setNewCategory] = useState('');

  const formatSize = (bytes) => {
    if (bytes === 0) return '0 Bytes';
    const k = 1024;
    const sizes = ['Bytes', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
  };

  const handleSoftDelete = async (docId) => {
    if (window.confirm("Are you sure you want to soft-delete this document? (You can restore it later)")) {
      try {
        await api.deleteDocument(token, docId, false);
        onActionSuccess();
      } catch (err) {
        alert(err.message);
      }
    }
  };

  const handlePermanentPurge = async (docId) => {
    if (window.confirm("WARNING: Are you sure you want to PERMANENTLY delete this document? This will delete the database metadata, vector embeddings, and all files. This action is irreversible.")) {
      try {
        await api.deleteDocument(token, docId, true);
        onActionSuccess();
      } catch (err) {
        alert(err.message);
      }
    }
  };

  // Summary generation handler
  const handleGenerateSummary = async () => {
    if (!selectedDoc) return;
    setLoadingSummary(true);
    setSummaryResult('');
    try {
      const res = await api.summarizeDocument(token, selectedDoc.id, summaryType, focusQuery);
      setSummaryResult(res.summary);
    } catch (err) {
      setSummaryResult(`Error: ${err.message}`);
    } finally {
      setLoadingSummary(false);
    }
  };

  // Version compare handler
  const handleCompare = async () => {
    if (!selectedDoc) return;
    setLoadingCompare(true);
    setCompareResult(null);
    try {
      const res = await api.compareVersions(token, selectedDoc.id, v1, v2);
      setCompareResult(res);
    } catch (err) {
      alert(err.message);
    } finally {
      setLoadingCompare(false);
    }
  };

  // Category edit handler
  const handleUpdateCategory = async (docId) => {
    if (!newCategory.trim()) return;
    try {
      await api.updateCategory(token, docId, newCategory, 'approved');
      setEditingCategoryDoc(null);
      setNewCategory('');
      onActionSuccess();
    } catch (err) {
      alert(err.message);
    }
  };

  const isAdmin = user?.role === 'admin';

  return (
    <div className="w-full">
      <div className="overflow-hidden border border-slate-200 dark:border-slate-800 rounded-2xl bg-white/40 dark:bg-slate-900/40 backdrop-blur-sm">
        <table className="min-w-full divide-y divide-slate-200 dark:divide-slate-800 text-left text-sm">
          <thead className="bg-slate-100/60 dark:bg-slate-900/60 font-semibold text-slate-700 dark:text-slate-300">
            <tr>
              <th className="px-6 py-4">Filename</th>
              <th className="px-6 py-4">Category</th>
              <th className="px-6 py-4">Size</th>
              <th className="px-6 py-4">Version</th>
              <th className="px-6 py-4">Uploaded</th>
              <th className="px-6 py-4 text-right">Actions</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-200 dark:divide-slate-800">
            {documents.length === 0 ? (
              <tr>
                <td colSpan="6" className="px-6 py-12 text-center text-slate-500 dark:text-slate-400">
                  No documents found matching the filter criteria.
                </td>
              </tr>
            ) : (
              documents.map((doc) => (
                <tr key={doc.id} className="hover:bg-slate-50/50 dark:hover:bg-slate-800/20 transition-colors">
                  <td className="px-6 py-4">
                    <div className="flex items-center gap-3">
                      <div className="text-brand-600 bg-brand-500/10 p-2 rounded-xl">
                        <FileText size={18} />
                      </div>
                      <span className="font-semibold text-slate-800 dark:text-slate-200 truncate max-w-xs" title={doc.name}>
                        {doc.name}
                      </span>
                    </div>
                  </td>
                  <td className="px-6 py-4">
                    {editingCategoryDoc === doc.id ? (
                      <div className="flex items-center gap-2">
                        <select
                          value={newCategory}
                          onChange={(e) => setNewCategory(e.target.value)}
                          className="px-2 py-1 text-xs border border-slate-300 rounded bg-transparent dark:border-slate-700 dark:bg-slate-950 font-semibold text-slate-700 dark:text-slate-300 uppercase"
                        >
                          <option value="Unknown">Select Department</option>
                          {categories.map((cat) => (
                            <option key={cat} value={cat}>{cat}</option>
                          ))}
                        </select>
                        <button
                          onClick={() => handleUpdateCategory(doc.id)}
                          className="text-xs text-emerald-500 font-semibold hover:underline"
                        >
                          Save
                        </button>
                        <button
                          onClick={() => setEditingCategoryDoc(null)}
                          className="text-xs text-slate-400 font-semibold hover:underline"
                        >
                          Cancel
                        </button>
                      </div>
                    ) : (
                      <div className="flex items-center gap-2">
                        <span className="px-2.5 py-0.5 rounded-full text-xs font-semibold bg-brand-100 text-brand-700 dark:bg-brand-950/40 dark:text-brand-300 uppercase tracking-wider">
                          {doc.category}
                        </span>
                        {doc.category_status === 'pending' && (
                          <span className="px-2 py-0.5 rounded-full text-[10px] font-semibold bg-amber-500/10 text-amber-500 uppercase">
                            Pending
                          </span>
                        )}
                        {isAdmin && (
                          <button
                            onClick={() => {
                              setEditingCategoryDoc(doc.id);
                              setNewCategory(doc.category);
                            }}
                            className="text-slate-400 hover:text-brand-500 transition-colors"
                            title="Edit Category"
                          >
                            <Edit3 size={13} />
                          </button>
                        )}
                      </div>
                    )}
                  </td>
                  <td className="px-6 py-4 text-slate-600 dark:text-slate-400 font-medium">
                    {formatSize(doc.size_bytes)}
                  </td>
                  <td className="px-6 py-4">
                    <span className="font-bold text-slate-700 dark:text-slate-300">
                      v{doc.version}
                    </span>
                  </td>
                  <td className="px-6 py-4 text-slate-500 dark:text-slate-400 text-xs">
                    {new Date(doc.created_at).toLocaleDateString()}
                  </td>
                  <td className="px-6 py-4 text-right">
                    <div className="flex items-center justify-end gap-2">
                      {/* Summary Toggle */}
                      <button
                        onClick={async () => {
                          const detailedDoc = await api.getDocumentDetails(token, doc.id);
                          setSelectedDoc(detailedDoc);
                          setV1(detailedDoc.version);
                          setV2(Math.max(1, detailedDoc.version - 1));
                          setSummaryResult('');
                          setShowSummaryModal(true);
                        }}
                        className="p-2 rounded-xl text-slate-500 hover:text-brand-600 hover:bg-slate-100 dark:hover:bg-slate-800 transition-colors"
                        title="AI Summaries"
                      >
                        <Sparkles size={16} />
                      </button>

                      {/* Compare Versions */}
                      {doc.version > 1 && (
                        <button
                          onClick={async () => {
                            const detailedDoc = await api.getDocumentDetails(token, doc.id);
                            setSelectedDoc(detailedDoc);
                            setV1(detailedDoc.version);
                            setV2(Math.max(1, detailedDoc.version - 1));
                            setCompareResult(null);
                            setShowVersionModal(true);
                          }}
                          className="p-2 rounded-xl text-slate-500 hover:text-cyan-600 hover:bg-slate-100 dark:hover:bg-slate-800 transition-colors"
                          title="Compare Versions"
                        >
                          <ArrowRightLeft size={16} />
                        </button>
                      )}

                      {/* Soft Delete */}
                      <button
                        onClick={() => handleSoftDelete(doc.id)}
                        className="p-2 rounded-xl text-slate-500 hover:text-red-500 hover:bg-red-50 dark:hover:bg-red-950/20 transition-colors"
                        title="Delete Document"
                      >
                        <Trash2 size={16} />
                      </button>

                      {/* Permanent Purge for Admins */}
                      {isAdmin && (
                        <button
                          onClick={() => handlePermanentPurge(doc.id)}
                          className="p-2 rounded-xl text-slate-400 hover:text-red-600 hover:bg-red-100 dark:hover:bg-red-950/40 transition-colors font-bold text-xs"
                          title="Permanent Purge"
                        >
                          Purge
                        </button>
                      )}
                    </div>
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>

      {/* AI SUMMARIES MODAL */}
      {showSummaryModal && selectedDoc && (
        <div className="fixed inset-0 bg-slate-950/70 backdrop-blur-sm z-50 flex items-center justify-center p-4">
          <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl w-full max-w-2xl max-h-[85vh] flex flex-col overflow-hidden shadow-2xl animate-in fade-in zoom-in-95 duration-200">
            <div className="flex items-center justify-between p-6 border-b border-slate-200 dark:border-slate-800">
              <div>
                <h3 className="font-bold text-lg text-slate-800 dark:text-slate-100">AI Summarization</h3>
                <p className="text-xs text-slate-500 mt-0.5">{selectedDoc.name}</p>
              </div>
              <button
                onClick={() => setShowSummaryModal(false)}
                className="text-slate-400 hover:text-slate-600 dark:hover:text-slate-200 p-2 rounded-lg"
              >
                <X size={18} />
              </button>
            </div>

            <div className="p-6 overflow-y-auto space-y-4 flex-1">
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="block text-xs font-semibold text-slate-500 mb-1.5 uppercase">Summary Type</label>
                  <select
                    value={summaryType}
                    onChange={(e) => setSummaryType(e.target.value)}
                    className="w-full px-3 py-2 border border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-950 rounded-xl text-sm"
                  >
                    <option value="general">General Summary</option>
                    <option value="detailed">Detailed Summary</option>
                    <option value="section">Section-wise Summary</option>
                    <option value="focused">Focused Summary</option>
                  </select>
                </div>

                {summaryType === 'focused' && (
                  <div>
                    <label className="block text-xs font-semibold text-slate-500 mb-1.5 uppercase">Focus Target</label>
                    <input
                      type="text"
                      placeholder="e.g. Leave rules, termination clauses"
                      value={focusQuery}
                      onChange={(e) => setFocusQuery(e.target.value)}
                      className="w-full px-3 py-2 border border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-950 rounded-xl text-sm"
                    />
                  </div>
                )}
              </div>

              <button
                onClick={handleGenerateSummary}
                disabled={loadingSummary}
                className="w-full flex items-center justify-center gap-2 py-3 bg-brand-600 hover:bg-brand-700 text-white rounded-xl text-sm font-semibold transition-all disabled:opacity-50"
              >
                {loadingSummary ? (
                  <>
                    <RefreshCw size={16} className="animate-spin" />
                    Analyzing Text & Compiling Summary...
                  </>
                ) : (
                  <>
                    <Sparkles size={16} />
                    Generate Summary
                  </>
                )}
              </button>

              {summaryResult && (
                <div className="border border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-950 rounded-2xl p-6 text-sm leading-relaxed text-slate-700 dark:text-slate-300 font-normal whitespace-pre-line max-h-80 overflow-y-auto">
                  {summaryResult}
                </div>
              )}
            </div>
          </div>
        </div>
      )}

      {/* VERSION COMPARISON MODAL */}
      {showVersionModal && selectedDoc && (
        <div className="fixed inset-0 bg-slate-950/70 backdrop-blur-sm z-50 flex items-center justify-center p-4">
          <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl w-full max-w-4xl max-h-[85vh] flex flex-col overflow-hidden shadow-2xl animate-in fade-in zoom-in-95 duration-200">
            <div className="flex items-center justify-between p-6 border-b border-slate-200 dark:border-slate-800">
              <div>
                <h3 className="font-bold text-lg text-slate-800 dark:text-slate-100">Document Version History</h3>
                <p className="text-xs text-slate-500 mt-0.5">{selectedDoc.name}</p>
              </div>
              <button
                onClick={() => setShowVersionModal(false)}
                className="text-slate-400 hover:text-slate-600 dark:hover:text-slate-200 p-2 rounded-lg"
              >
                <X size={18} />
              </button>
            </div>

            <div className="p-6 overflow-y-auto space-y-6 flex-1">
              <div className="flex items-center gap-4 bg-slate-50 dark:bg-slate-950 p-4 rounded-xl">
                <div className="flex-1">
                  <label className="block text-xs font-semibold text-slate-500 mb-1 uppercase">Compare Version</label>
                  <select
                    value={v1}
                    onChange={(e) => setV1(parseInt(e.target.value))}
                    className="w-full px-3 py-2 border border-slate-200 dark:border-slate-800 bg-transparent rounded-xl text-sm"
                  >
                    {selectedDoc.versions?.map((v) => (
                      <option key={v.id} value={v.version}>v{v.version} ({new Date(v.created_at).toLocaleDateString()})</option>
                    ))}
                  </select>
                </div>
                <span className="text-slate-400 font-bold text-sm mt-5">VS</span>
                <div className="flex-1">
                  <label className="block text-xs font-semibold text-slate-500 mb-1 uppercase">With Version</label>
                  <select
                    value={v2}
                    onChange={(e) => setV2(parseInt(e.target.value))}
                    className="w-full px-3 py-2 border border-slate-200 dark:border-slate-800 bg-transparent rounded-xl text-sm"
                  >
                    {selectedDoc.versions?.map((v) => (
                      <option key={v.id} value={v.version}>v{v.version} ({new Date(v.created_at).toLocaleDateString()})</option>
                    ))}
                  </select>
                </div>
                <button
                  onClick={handleCompare}
                  disabled={loadingCompare || v1 === v2}
                  className="mt-5 px-6 py-2 bg-brand-600 hover:bg-brand-700 text-white rounded-xl text-sm font-semibold transition-all disabled:opacity-50"
                >
                  {loadingCompare ? 'Analyzing...' : 'Compare'}
                </button>
              </div>

              {compareResult && (
                <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                  {/* AI summary diff */}
                  <div className="border border-slate-200 dark:border-slate-800 rounded-2xl p-5 bg-purple-500/5">
                    <h4 className="font-bold text-xs uppercase tracking-wider text-purple-700 dark:text-purple-400 mb-3 flex items-center gap-1.5">
                      <Sparkles size={14} />
                      AI Changelog Summary
                    </h4>
                    <p className="text-sm leading-relaxed text-slate-700 dark:text-slate-300 font-normal whitespace-pre-line">
                      {compareResult.diff_summary}
                    </p>
                  </div>

                  {/* Line by line diff */}
                  <div className="border border-slate-200 dark:border-slate-800 rounded-2xl p-5 bg-slate-950 text-slate-100 font-mono text-xs overflow-x-auto max-h-72">
                    <h4 className="font-bold text-xs uppercase tracking-wider text-slate-400 mb-3 font-sans">
                      Unified Diff Outflow
                    </h4>
                    {compareResult.text_diff ? (
                      <pre className="whitespace-pre">
                        {compareResult.text_diff.split('\n').map((line, i) => {
                          let colorClass = 'text-slate-400';
                          if (line.startsWith('+')) colorClass = 'text-emerald-400';
                          if (line.startsWith('-')) colorClass = 'text-red-400';
                          return <div key={i} className={colorClass}>{line}</div>;
                        })}
                      </pre>
                    ) : (
                      <span className="text-slate-500 font-sans">No text differences found between these versions.</span>
                    )}
                  </div>
                </div>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
