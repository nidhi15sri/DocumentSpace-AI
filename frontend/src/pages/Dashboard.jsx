import React, { useState, useEffect } from 'react';
import { Database, FileWarning, Files, History, TrendingUp, ShieldCheck } from 'lucide-react';
import { api } from '../services/api';
import { useAuth } from '../context/AuthContext';

export default function Dashboard() {
  const { token } = useAuth();
  const [stats, setStats] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    const fetchStats = async () => {
      try {
        const res = await api.getDashboardStats(token);
        setStats(res);
      } catch (err) {
        setError(err.message);
      } finally {
        setLoading(false);
      }
    };
    fetchStats();
  }, [token]);

  const formatSize = (bytes) => {
    if (bytes === 0) return '0 Bytes';
    const k = 1024;
    const sizes = ['Bytes', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center h-full text-slate-500">
        <div className="flex flex-col items-center gap-3">
          <div className="h-8 w-8 rounded-full border-4 border-brand-500 border-t-transparent animate-spin"></div>
          <span className="font-semibold text-sm">Aggregating Workspace Intelligence...</span>
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="p-6 bg-red-500/10 border border-red-500/20 text-red-500 rounded-2xl m-8">
        Failed to fetch dashboard data: {error}
      </div>
    );
  }

  const kpis = [
    { label: 'Total Index Collection', value: stats.total_documents, subtitle: 'Active documents', icon: Files, color: 'text-indigo-600 bg-indigo-500/10' },
    { label: 'Global Storage Used', value: formatSize(stats.storage_usage_bytes), subtitle: 'Flat filesystem', icon: Database, color: 'text-violet-600 bg-violet-500/10' },
    { label: 'Redundant Duplicates', value: stats.total_duplicates_count, subtitle: 'Checksum matching', icon: FileWarning, color: 'text-rose-600 bg-rose-500/10' },
  ];

  // SVG Chart Computations
  const categories = Object.keys(stats.category_distribution);
  const counts = Object.values(stats.category_distribution);
  const totalCounts = counts.reduce((a, b) => a + b, 0);

  // Generate SVG Pie parameters
  let cumulativePercent = 0;
  const pieSlices = categories.map((cat, i) => {
    const count = stats.category_distribution[cat];
    const percent = totalCounts > 0 ? (count / totalCounts) : 0;
    
    // Slice coordinates
    const startX = Math.cos(2 * Math.PI * cumulativePercent);
    const startY = Math.sin(2 * Math.PI * cumulativePercent);
    cumulativePercent += percent;
    const endX = Math.cos(2 * Math.PI * cumulativePercent);
    const endY = Math.sin(2 * Math.PI * cumulativePercent);
    
    const largeArcFlag = percent > 0.5 ? 1 : 0;
    
    // Path string
    const pathData = totalCounts > 0 ? [
      `M 0 0`,
      `L ${startX} ${startY}`,
      `A 1 1 0 ${largeArcFlag} 1 ${endX} ${endY}`,
      `Z`
    ].join(' ') : '';

    // Slice Color Palette
    const colors = [
      '#6366f1', '#a855f7', '#ec4899', '#3b82f6', '#14b8a6', 
      '#10b981', '#f59e0b', '#ef4444', '#64748b'
    ];
    const fill = colors[i % colors.length];

    return { label: cat, percent, pathData, fill, count };
  });

  return (
    <div className="p-8 space-y-8 premium-gradient-bg min-h-screen">
      {/* KPI Cards Grid */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        {kpis.map((kpi, idx) => {
          const Icon = kpi.icon;
          return (
            <div key={idx} className="glass-card p-6 flex items-center justify-between">
              <div>
                <span className="text-xs font-semibold text-slate-500 dark:text-slate-400 uppercase tracking-wider block mb-1">
                  {kpi.label}
                </span>
                <span className="text-2xl font-bold text-slate-800 dark:text-slate-100 block">
                  {kpi.value}
                </span>
                <span className="text-xs text-slate-400 font-medium block mt-1">
                  {kpi.subtitle}
                </span>
              </div>
              <div className={`p-4 rounded-2xl ${kpi.color}`}>
                <Icon size={24} />
              </div>
            </div>
          );
        })}
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
        {/* Category distribution Pie chart card */}
        <div className="glass-card p-6">
          <h3 className="font-bold text-base text-slate-800 dark:text-slate-200 mb-6 flex items-center gap-2">
            <TrendingUp size={18} className="text-brand-500" />
            Category Distribution
          </h3>
          <div className="flex flex-col md:flex-row items-center gap-8 justify-center">
            {totalCounts > 0 ? (
              <>
                {/* Dynamic SVG pie */}
                <svg viewBox="-1.2 -1.2 2.4 2.4" className="w-48 h-48 -rotate-90">
                  {pieSlices.map((slice, i) => (
                    <path
                      key={i}
                      d={slice.pathData}
                      fill={slice.fill}
                      className="transition-transform duration-300 hover:scale-105 origin-center cursor-pointer"
                      title={`${slice.label}: ${slice.count}`}
                    />
                  ))}
                </svg>

                {/* Legend list */}
                <div className="space-y-2.5">
                  {pieSlices.map((slice, i) => (
                    <div key={i} className="flex items-center gap-3 text-xs">
                      <div className="w-3.5 h-3.5 rounded-full" style={{ backgroundColor: slice.fill }}></div>
                      <span className="font-semibold text-slate-700 dark:text-slate-300">{slice.label}</span>
                      <span className="text-slate-400 font-medium">
                        {slice.count} ({Math.round(slice.percent * 100)}%)
                      </span>
                    </div>
                  ))}
                </div>
              </>
            ) : (
              <span className="text-slate-500 text-sm py-12">No active data files. Upload some documents to initialize charts.</span>
            )}
          </div>
        </div>

        {/* Upload timeline card */}
        <div className="glass-card p-6">
          <h3 className="font-bold text-base text-slate-800 dark:text-slate-200 mb-6 flex items-center gap-2">
            <History size={18} className="text-brand-500" />
            Upload Ingestion History (Last 7 Days)
          </h3>
          <div className="h-48 flex items-end justify-between gap-4 px-4 pt-4 border-b border-l border-slate-200 dark:border-slate-800">
            {stats.upload_history.map((entry, idx) => {
              // Calculate dynamic height based on max uploads
              const maxUploads = Math.max(...stats.upload_history.map(u => u.count), 1);
              const heightPercent = `${(entry.count / maxUploads) * 80 + 5}%`;
              return (
                <div key={idx} className="flex-1 flex flex-col items-center group relative">
                  <div
                    style={{ height: heightPercent }}
                    className="w-full bg-brand-500/80 hover:bg-brand-600 dark:bg-brand-600/70 dark:hover:bg-brand-500 rounded-t-lg transition-all duration-300 shadow shadow-brand-500/10 cursor-pointer"
                  ></div>
                  {/* Tooltip */}
                  <span className="absolute -top-8 bg-slate-900 text-white dark:bg-white dark:text-slate-950 text-[10px] font-bold px-2 py-1 rounded shadow opacity-0 group-hover:opacity-100 transition-opacity z-10">
                    {entry.count} files
                  </span>
                  <span className="text-[10px] text-slate-400 font-semibold mt-2 truncate w-full text-center">
                    {entry.date.slice(5)}
                  </span>
                </div>
              );
            })}
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
        {/* Duplicate warning cards */}
        <div className="glass-card p-6 lg:col-span-1">
          <h3 className="font-bold text-base text-slate-800 dark:text-slate-200 mb-6 flex items-center gap-2">
            <FileWarning size={18} className="text-rose-500" />
            Duplicate File Alert
          </h3>
          <div className="space-y-4 max-h-[35vh] overflow-y-auto pr-1">
            {stats.duplicate_groups.length === 0 ? (
              <div className="flex flex-col items-center justify-center py-8 text-slate-500 dark:text-slate-400">
                <ShieldCheck size={36} className="text-emerald-500 mb-2" />
                <span className="text-xs font-semibold">Workspace is Clean</span>
                <span className="text-[10px] mt-0.5">No duplicate checksums found.</span>
              </div>
            ) : (
              stats.duplicate_groups.map((group, idx) => (
                <div key={idx} className="border border-rose-500/10 bg-rose-500/5 rounded-xl p-4 text-xs space-y-2">
                  <div className="flex items-center justify-between">
                    <span className="font-bold text-rose-600 uppercase tracking-widest text-[10px]">MD5 Checksum Group</span>
                    <span className="text-[9px] text-slate-400 font-mono truncate w-24" title={group.checksum}>
                      {group.checksum}
                    </span>
                  </div>
                  <div className="space-y-1">
                    {group.files.map((f, i) => (
                      <div key={i} className="text-slate-700 dark:text-slate-300 font-medium truncate flex items-center gap-1">
                        <span className="w-1.5 h-1.5 rounded-full bg-rose-500"></span>
                        {f.name} ({formatSize(f.size_bytes)})
                      </div>
                    ))}
                  </div>
                </div>
              ))
            )}
          </div>
        </div>

        {/* Recent activities audit feed */}
        <div className="glass-card p-6 lg:col-span-2">
          <h3 className="font-bold text-base text-slate-800 dark:text-slate-200 mb-6 flex items-center gap-2">
            <History size={18} className="text-brand-500" />
            Compliance Audit Activity Logs
          </h3>
          <div className="space-y-3 max-h-[35vh] overflow-y-auto pr-1">
            {stats.recent_activity.length === 0 ? (
              <span className="text-slate-500 text-xs block text-center py-12">No recent audit log history.</span>
            ) : (
              stats.recent_activity.map((act) => (
                <div key={act.id} className="flex justify-between items-center text-xs p-3 rounded-xl bg-slate-50/50 dark:bg-slate-900/60 border border-slate-200/30 dark:border-slate-800/30">
                  <div className="flex flex-col">
                    <span className="font-semibold text-slate-800 dark:text-slate-200">
                      {act.email}
                    </span>
                    <span className="text-slate-500 dark:text-slate-400 mt-0.5">
                      {act.details}
                    </span>
                  </div>
                  <div className="text-right shrink-0">
                    <span className="px-2 py-0.5 rounded font-bold text-[9px] uppercase tracking-wider bg-brand-100 text-brand-700 dark:bg-brand-950/40 dark:text-brand-300">
                      {act.action}
                    </span>
                    <span className="text-[10px] text-slate-400 block mt-1">
                      {new Date(act.created_at).toLocaleTimeString()}
                    </span>
                  </div>
                </div>
              ))
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
