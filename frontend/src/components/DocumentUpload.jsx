import React, { useState, useRef } from 'react';
import { UploadCloud, FileText, CheckCircle2, AlertCircle, Loader2 } from 'lucide-react';
import { api } from '../services/api';
import { useAuth } from '../context/AuthContext';

export default function DocumentUpload({ onUploadSuccess }) {
  const { token } = useAuth();
  const [dragActive, setDragActive] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [message, setMessage] = useState(null);
  const fileInputRef = useRef(null);

  const handleDrag = (e) => {
    e.preventDefault();
    e.stopPropagation();
    if (e.type === "dragenter" || e.type === "dragover") {
      setDragActive(true);
    } else if (e.type === "dragleave") {
      setDragActive(false);
    }
  };

  const handleDrop = async (e) => {
    e.preventDefault();
    e.stopPropagation();
    setDragActive(false);

    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      await uploadFiles(e.dataTransfer.files);
    }
  };

  const handleChange = async (e) => {
    e.preventDefault();
    if (e.target.files && e.target.files[0]) {
      await uploadFiles(e.target.files);
    }
  };

  const uploadFiles = async (fileList) => {
    setUploading(true);
    setMessage(null);
    try {
      const filesArray = Array.from(fileList);
      
      // Filter allowed extensions
      const allowedExts = ['.pdf', '.docx', '.doc', '.pptx', '.ppt', '.csv', '.txt', '.md', '.zip'];
      const invalidFiles = filesArray.filter(file => {
        const ext = file.name.slice((file.name.lastIndexOf(".") - 1 >>> 0) + 2).toLowerCase();
        return !allowedExts.includes('.' + ext);
      });

      if (invalidFiles.length > 0) {
        throw new Error(`Unsupported file type in batch. Allowed: PDF, DOCX, PPTX, CSV, TXT, ZIP.`);
      }

      await api.uploadDocuments(token, filesArray);
      setMessage({ type: 'success', text: `Successfully processed and indexed ${filesArray.length} document(s).` });
      
      // Clear file input
      if (fileInputRef.current) fileInputRef.current.value = "";
      
      if (onUploadSuccess) {
        onUploadSuccess();
      }
    } catch (err) {
      console.error(err);
      setMessage({ type: 'error', text: err.message || 'Failed to upload documents.' });
    } finally {
      setUploading(false);
    }
  };

  const onButtonClick = () => {
    fileInputRef.current.click();
  };

  return (
    <div className="w-full">
      <form
        onDragEnter={handleDrag}
        onDragOver={handleDrag}
        onDragLeave={handleDrag}
        onDrop={handleDrop}
        onSubmit={(e) => e.preventDefault()}
        className={`w-full border-2 border-dashed rounded-2xl p-8 flex flex-col items-center justify-center transition-all ${
          dragActive
            ? 'border-brand-500 bg-brand-50/20 dark:bg-brand-950/10'
            : 'border-slate-300 dark:border-slate-800 bg-white/40 dark:bg-slate-900/40'
        }`}
      >
        <input
          ref={fileInputRef}
          type="file"
          multiple
          onChange={handleChange}
          className="hidden"
          accept=".pdf,.docx,.doc,.pptx,.ppt,.csv,.txt,.md,.zip"
        />

        <div className="bg-brand-100 dark:bg-brand-950/30 text-brand-600 dark:text-brand-400 p-4 rounded-full mb-4">
          {uploading ? (
            <Loader2 size={32} className="animate-spin" />
          ) : (
            <UploadCloud size={32} />
          )}
        </div>

        <h3 className="font-semibold text-slate-800 dark:text-slate-100 mb-1">
          {uploading ? 'Processing Document Vector Index...' : 'Drag & Drop documents here'}
        </h3>
        <p className="text-xs text-slate-500 dark:text-slate-400 mb-4 text-center max-w-md">
          Supports PDF, DOCX, ZIP, CSV, PPTX, or TXT. Automatic extraction, zero-shot categorizing, and semantic indexing.
        </p>

        {!uploading && (
          <button
            type="button"
            onClick={onButtonClick}
            className="px-5 py-2.5 bg-brand-600 hover:bg-brand-700 text-white rounded-xl text-sm font-semibold shadow-md shadow-brand-500/20 transition-all"
          >
            Browse Files
          </button>
        )}
      </form>

      {message && (
        <div
          className={`mt-4 p-4 rounded-xl flex items-start gap-3 border text-sm ${
            message.type === 'success'
              ? 'bg-emerald-500/10 border-emerald-500/20 text-emerald-700 dark:text-emerald-300'
              : 'bg-red-500/10 border-red-500/20 text-red-700 dark:text-red-300'
          }`}
        >
          {message.type === 'success' ? (
            <CheckCircle2 size={18} className="mt-0.5 shrink-0" />
          ) : (
            <AlertCircle size={18} className="mt-0.5 shrink-0" />
          )}
          <span>{message.text}</span>
        </div>
      )}
    </div>
  );
}
