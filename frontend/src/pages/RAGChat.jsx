import React, { useState, useEffect, useRef } from 'react';
import { Send, Sparkles, BookOpen, Search, ArrowRight, ShieldAlert, Cpu, Layers } from 'lucide-react';
import { api } from '../services/api';
import { useAuth } from '../context/AuthContext';

export default function RAGChat() {
  const { token } = useAuth();
  
  // Chat History
  const [messages, setMessages] = useState([
    {
      role: 'assistant',
      content: 'Hello! I am your AI Knowledge Space Assistant. Ask me anything regarding your documents, sheets, or code logs.',
      citations: []
    }
  ]);
  const [chatInput, setChatInput] = useState('');
  const [loadingChat, setLoadingChat] = useState(false);
  const chatBottomRef = useRef(null);

  // LLM Config state
  const [provider, setProvider] = useState('gemini'); // mock, gemini, openai, ollama
  const [modelName, setModelName] = useState('');

  // Selected citation detail drawer
  const [activeCitation, setActiveCitation] = useState(null);

  useEffect(() => {
    if (chatBottomRef.current) {
      chatBottomRef.current.scrollIntoView({ behavior: 'smooth' });
    }
  }, [messages, loadingChat]);

  const handleSendChat = async (e) => {
    e.preventDefault();
    if (!chatInput.trim() || loadingChat) return;

    const userPrompt = chatInput;
    setChatInput('');
    setMessages((prev) => [...prev, { role: 'user', content: userPrompt }]);
    setLoadingChat(true);

    // Compile message history format (FastAPI schema: List[Dict[str, str]])
    const historyPayload = messages.map(msg => ({
      role: msg.role,
      content: msg.content
    }));

    try {
      const res = await api.askQuestion(token, userPrompt, historyPayload, provider, modelName);
      setMessages((prev) => [
        ...prev,
        {
          role: 'assistant',
          content: res.answer,
          citations: res.citations || [],
          confidence: res.confidence_score
        }
      ]);
    } catch (err) {
      setMessages((prev) => [
        ...prev,
        {
          role: 'assistant',
          content: `Failed to fetch response: ${err.message}. Please verify your API configurations in your backend or switch LLM providers.`,
          citations: []
        }
      ]);
    } finally {
      setLoadingChat(false);
    }
  };



  const getConfidenceColor = (score) => {
    if (score >= 0.75) return 'text-emerald-500 bg-emerald-500/10 border-emerald-500/20';
    if (score >= 0.5) return 'text-amber-500 bg-amber-500/10 border-amber-500/20';
    return 'text-rose-500 bg-rose-500/10 border-rose-500/20';
  };

  return (
    <div className="flex h-[calc(100vh-4rem)] overflow-hidden bg-slate-50 dark:bg-slate-950 font-sans premium-gradient-bg">
      {/* Main Chat/Search Area */}
      <div className="flex-1 flex flex-col h-full border-r border-slate-200/50 dark:border-slate-800/50">
        
        {/* Sub-Header bar */}
        <div className="px-6 py-4 bg-white/40 dark:bg-slate-900/40 border-b border-slate-200/50 dark:border-slate-800/50 flex flex-col sm:flex-row items-center justify-between gap-4">
          {/* AI Knowledge Space Chat */}
          <div className="flex items-center gap-2">
            <Sparkles size={16} className="text-brand-500" />
            <span className="font-bold text-sm uppercase tracking-wider text-slate-800 dark:text-slate-200">
              Knowledge Chat Dialog
            </span>
          </div>

          {/* Model Config Inputs */}
          <div className="flex items-center gap-2">
            <Cpu size={14} className="text-slate-400" />
            <select
              value={provider}
              onChange={(e) => setProvider(e.target.value)}
              className="px-3 py-1.5 text-xs border border-slate-200 dark:border-slate-800 bg-white/50 dark:bg-slate-950 rounded-xl font-semibold uppercase tracking-wider text-slate-600 dark:text-slate-300"
            >
              <option value="gemini">Google Gemini API</option>
              <option value="openai">OpenAI GPT API</option>
              <option value="ollama">Ollama Local</option>
              <option value="mock">Offline Mock Engine</option>
            </select>

            {provider === 'ollama' && (
              <input
                type="text"
                value={modelName}
                onChange={(e) => setModelName(e.target.value)}
                placeholder="Model: llama3"
                className="px-3 py-1.5 border border-slate-200 dark:border-slate-800 bg-white/50 dark:bg-slate-950 text-xs rounded-xl font-semibold w-28"
              />
            )}
          </div>
        </div>

        {/* CHAT INTERFACE MODE */}
          <div className="flex-1 flex flex-col h-full overflow-hidden">
            {/* Messages box */}
            <div className="flex-1 overflow-y-auto p-6 space-y-6">
              {messages.map((msg, idx) => (
                <div
                  key={idx}
                  className={`flex ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}
                >
                  <div
                    className={`max-w-[75%] rounded-2xl p-5 border text-sm leading-relaxed ${
                      msg.role === 'user'
                        ? 'bg-brand-600 border-brand-500 text-white font-normal shadow-md shadow-brand-500/10'
                        : 'bg-white/70 dark:bg-slate-900/70 border-slate-200/50 dark:border-slate-800/50 text-slate-800 dark:text-slate-200'
                    }`}
                  >
                    <div>{msg.content}</div>

                    {/* Confidence Score Gauge */}
                    {msg.role === 'assistant' && msg.confidence !== undefined && (
                      <div className="flex items-center gap-2 mt-4 pt-3 border-t border-slate-100 dark:border-slate-800">
                        <span className="text-[10px] uppercase font-bold tracking-widest text-slate-400">Confidence Match</span>
                        <span className={`px-2 py-0.5 rounded text-[10px] font-bold border ${getConfidenceColor(msg.confidence)}`}>
                          {Math.round(msg.confidence * 100)}%
                        </span>
                      </div>
                    )}

                    {/* Citations badges list */}
                    {msg.role === 'assistant' && msg.citations && msg.citations.length > 0 && (
                      <div className="mt-4 pt-3 border-t border-slate-100 dark:border-slate-800 space-y-2">
                        <span className="text-[10px] uppercase font-bold tracking-widest text-slate-400 block mb-1">Citations Sources</span>
                        <div className="flex flex-wrap gap-2">
                          {msg.citations.map((cit, cIdx) => (
                            <button
                              key={cIdx}
                              onClick={() => setActiveCitation(cit)}
                              className="flex items-center gap-1 bg-slate-100 hover:bg-slate-200 dark:bg-slate-800 dark:hover:bg-slate-700 text-slate-600 dark:text-slate-300 px-2.5 py-1 rounded-lg text-xs font-semibold border border-slate-200/30 dark:border-slate-700/30 transition-all"
                            >
                              <BookOpen size={11} />
                              {cit.document_name} (Page {cit.page_number})
                            </button>
                          ))}
                        </div>
                      </div>
                    )}
                  </div>
                </div>
              ))}
              {loadingChat && (
                <div className="flex justify-start">
                  <div className="bg-white/70 dark:bg-slate-900/70 border border-slate-200/50 dark:border-slate-800/50 rounded-2xl p-5 text-sm flex items-center gap-3">
                    <div className="h-4 w-4 rounded-full border-2 border-brand-500 border-t-transparent animate-spin"></div>
                    <span className="text-slate-500 font-semibold animate-pulse">Running Semantic Synthesis...</span>
                  </div>
                </div>
              )}
              <div ref={chatBottomRef}></div>
            </div>

            {/* Input bar */}
            <form onSubmit={handleSendChat} className="p-6 bg-white/40 dark:bg-slate-900/40 border-t border-slate-200/50 dark:border-slate-800/50 flex gap-4">
              <input
                type="text"
                value={chatInput}
                onChange={(e) => setChatInput(e.target.value)}
                placeholder="Ask a question..."
                className="flex-1 px-4 py-3 bg-white dark:bg-slate-950 border border-slate-200 dark:border-slate-800 rounded-xl text-sm"
              />
              <button
                type="submit"
                disabled={loadingChat || !chatInput.trim()}
                className="px-5 py-3 bg-brand-600 hover:bg-brand-700 text-white rounded-xl text-sm font-semibold shadow-md shadow-brand-500/20 disabled:opacity-50 transition-all flex items-center gap-2"
              >
                <Send size={16} />
              </button>
            </form>
          </div>
        </div>

      {/* Slide-out Citation Detail Panel */}
      {activeCitation && (
        <div className="w-80 h-full bg-white dark:bg-slate-900 border-l border-slate-200/50 dark:border-slate-800/50 flex flex-col p-6 overflow-hidden animate-in slide-in-from-right duration-200">
          <div className="flex items-center justify-between border-b border-slate-200 dark:border-slate-800 pb-4 mb-4">
            <h3 className="font-bold text-sm text-slate-800 dark:text-slate-200 uppercase tracking-wider flex items-center gap-1.5">
              <BookOpen size={16} className="text-brand-500" />
              Source Context
            </h3>
            <button
              onClick={() => setActiveCitation(null)}
              className="text-slate-400 hover:text-slate-600 dark:hover:text-slate-200 text-xs font-semibold uppercase"
            >
              Close
            </button>
          </div>
          <div className="flex-1 overflow-y-auto space-y-4 text-xs leading-relaxed text-slate-600 dark:text-slate-300 font-normal">
            <div>
              <span className="block text-[10px] uppercase font-bold text-slate-400 tracking-widest mb-0.5">Filename</span>
              <span className="font-semibold text-slate-800 dark:text-slate-100">{activeCitation.document_name}</span>
            </div>
            <div>
              <span className="block text-[10px] uppercase font-bold text-slate-400 tracking-widest mb-0.5">Page Location</span>
              <span className="font-semibold text-slate-800 dark:text-slate-100">Page {activeCitation.page_number}</span>
            </div>
            <div className="border border-slate-200/40 dark:border-slate-800/40 p-4 rounded-xl bg-slate-50 dark:bg-slate-950 font-normal max-h-96 overflow-y-auto whitespace-pre-wrap">
              {activeCitation.snippet}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
