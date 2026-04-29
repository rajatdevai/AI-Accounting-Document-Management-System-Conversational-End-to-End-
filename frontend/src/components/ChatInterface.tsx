import React, { useState, useRef, useEffect } from 'react';
import { 
  Send, Bot, User, Loader2, Coins, FileText, 
  BarChart3, LayoutDashboard, FileSpreadsheet, 
  Settings, LogOut, ChevronRight, PieChart,
  Bell, Search, Trash2, Calendar, CreditCard,
  CheckCircle2, AlertCircle
} from 'lucide-react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import { useChatStore } from '../store/chatStore';

type View = 'command' | 'ledger' | 'invoices' | 'settings';

export const ChatInterface = () => {
  const [currentView, setCurrentView] = useState<View>('command');
  const [summary, setSummary] = useState<any>({ revenue: 0, pending_invoices: 0, pending_tasks: 0, compliance: 98.2 });
  const [ledgerData, setLedgerData] = useState<any[]>([]);
  const [invoiceData, setInvoiceData] = useState<any[]>([]);

  const messages = useChatStore((state: any) => state.messages);
  const addMessage = useChatStore((state: any) => state.addMessage);
  const updateLastMessage = useChatStore((state: any) => state.updateLastMessage);
  const isStreaming = useChatStore((state: any) => state.isStreaming);
  const setStreaming = useChatStore((state: any) => state.setStreaming);
  const sessionId = useChatStore((state: any) => state.sessionId);
  const setSessionId = useChatStore((state: any) => state.setSessionId);
  const clearHistory = useChatStore((state: any) => state.clearHistory);
  
  const [input, setInput] = useState('');
  const scrollRef = useRef<HTMLDivElement>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);

  // Fetch summary on load
  useEffect(() => {
    fetch('http://localhost:8000/api/v1/dashboard/summary')
      .then(res => res.json())
      .then(data => setSummary(data))
      .catch(err => console.error("Summary fetch error", err));
  }, []);

  // Fetch view specific data
  useEffect(() => {
    if (currentView === 'ledger') {
      fetch('http://localhost:8000/api/v1/dashboard/ledger')
        .then(res => res.json())
        .then(data => setLedgerData(data));
    } else if (currentView === 'invoices') {
      fetch('http://localhost:8000/api/v1/dashboard/invoices')
        .then(res => res.json())
        .then(data => setInvoiceData(data));
    }
  }, [currentView]);

  useEffect(() => {
    scrollRef.current?.scrollTo(0, scrollRef.current.scrollHeight);
  }, [messages, currentView]);

  const handleFileUpload = async (event: React.ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0];
    if (!file) return;

    addMessage({ role: 'assistant', content: `Processing **${file.name}**...` });
    const formData = new FormData();
    formData.append('file', file);

    try {
      const response = await fetch('http://localhost:8000/api/v1/documents/upload', {
        method: 'POST',
        body: formData,
      });
      if (response.ok) {
        addMessage({ role: 'assistant', content: `✓ Uploaded **${file.name}**. System identifies this as a purchase invoice.` });
      }
    } catch (error) {}
  };

  const handleSend = async (customMessage?: string) => {
    const textToSend = customMessage || input;
    if (!textToSend.trim() || isStreaming) return;
    const userMsg = textToSend.trim();
    if (!customMessage) setInput('');
    addMessage({ role: 'user', content: userMsg });
    setStreaming(true);
    addMessage({ role: 'assistant', content: '' });

    try {
      const response = await fetch('http://localhost:8000/api/v1/chat/', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ message: userMsg, session_id: sessionId }),
      });
      const reader = response.body?.getReader();
      const decoder = new TextDecoder();
      if (reader) {
        while (true) {
          const { done, value } = await reader.read();
          if (done) break;
          const chunk = decoder.decode(value);
          const lines = chunk.split('\n');
          for (const line of lines) {
            if (line.startsWith('data: ')) {
              const dataStr = line.replace('data: ', '');
              if (dataStr === '[DONE]') { setStreaming(false); continue; }
              const data = JSON.parse(dataStr);
              if (data.token) updateLastMessage(data.token);
              if (data.session_id) setSessionId(data.session_id);
            }
          }
        }
      }
    } catch (err) { setStreaming(false); }
  };

  return (
    <div className="flex h-screen w-full bg-[#02040a] text-slate-200 overflow-hidden">
      
      {/* ── Left Sidebar (Global Navigation) ── */}
      <aside className="sidebar-panel h-full flex flex-col p-6">
        <div className="flex items-center gap-3 mb-10">
          <div className="w-10 h-10 bg-indigo-600 rounded-xl flex items-center justify-center shadow-lg shadow-indigo-500/20">
            <BarChart3 className="text-white w-6 h-6" />
          </div>
          <div>
            <h1 className="font-bold text-xl tracking-tight dv-logo">Datavibe</h1>
          </div>
        </div>

        <nav className="flex-1 space-y-2">
          <button 
            onClick={() => setCurrentView('command')}
            className={`w-full flex items-center gap-3 px-3 py-2 rounded-lg font-medium transition-all ${currentView === 'command' ? 'bg-indigo-600/10 text-indigo-400 border border-indigo-600/20' : 'text-slate-500 hover:text-slate-300'}`}
          >
            <LayoutDashboard size={18} />
            Command Center
          </button>
          <button 
            onClick={() => setCurrentView('ledger')}
            className={`w-full flex items-center gap-3 px-3 py-2 rounded-lg font-medium transition-all ${currentView === 'ledger' ? 'bg-indigo-600/10 text-indigo-400 border border-indigo-600/20' : 'text-slate-500 hover:text-slate-300'}`}
          >
            <FileSpreadsheet size={18} />
            General Ledger
          </button>
          <button 
            onClick={() => setCurrentView('invoices')}
            className={`w-full flex items-center gap-3 px-3 py-2 rounded-lg font-medium transition-all ${currentView === 'invoices' ? 'bg-indigo-600/10 text-indigo-400 border border-indigo-600/20' : 'text-slate-500 hover:text-slate-300'}`}
          >
            <PieChart size={18} />
            Invoices
          </button>
        </nav>

        <div className="mt-8 pt-8 border-t border-white/5 space-y-4">
          <div className="stat-card">
            <p className="text-[10px] text-slate-500 font-bold uppercase mb-1">Total Receivable</p>
            <h3 className="text-lg font-bold">₹{summary.revenue.toLocaleString()}</h3>
          </div>
          <div className="stat-card">
            <p className="text-[10px] text-slate-500 font-bold uppercase mb-1">Compliance Score</p>
            <div className="flex items-center gap-2">
              <div className="h-1 flex-1 bg-white/5 rounded-full overflow-hidden">
                <div className="h-full bg-indigo-500" style={{ width: `${summary.compliance}%` }}></div>
              </div>
              <span className="text-[10px] font-bold text-indigo-400">{summary.compliance}%</span>
            </div>
          </div>
        </div>

        <button onClick={clearHistory} className="mt-auto flex items-center gap-3 px-3 py-2 text-red-500/50 hover:text-red-500 transition-all font-medium text-xs">
          <Trash2 size={14} /> Clear History
        </button>
      </aside>

      {/* ── Main Workspace ── */}
      <section className="main-interaction h-full relative">
        <header className="h-16 flex items-center justify-between px-8 bg-black/20 backdrop-blur-md border-b border-white/5">
          <div className="flex items-center gap-2 text-xs font-semibold text-slate-500 capitalize">
            <span>Workspace</span>
            <ChevronRight size={12} />
            <span className="text-slate-300">{currentView.replace('-', ' ')}</span>
          </div>
          <div className="flex items-center gap-4">
             <div className="bg-emerald-500/10 text-emerald-500 px-3 py-1 rounded-full text-[10px] font-bold border border-emerald-500/20 flex items-center gap-1.5">
                <span className="w-1.5 h-1.5 rounded-full bg-emerald-500 animate-pulse"></span>
                SYSTEM STABLE
             </div>
          </div>
        </header>

        <main ref={scrollRef} className="flex-1 overflow-y-auto px-8 py-8 scroll-smooth">
          
          {currentView === 'command' && (
            <div className="max-w-4xl mx-auto space-y-10">
              {messages.map((msg: any, i: number) => (
                <div key={i} className={`flex gap-6 animate-slide-up ${msg.role === 'user' ? 'opacity-80' : ''}`}>
                  <div className={`mt-1 h-8 w-8 rounded-lg flex items-center justify-center flex-shrink-0 ${msg.role === 'user' ? 'bg-slate-800 text-slate-400' : 'bg-indigo-600/20 text-indigo-400 border border-indigo-600/30'}`}>
                    {msg.role === 'user' ? <User size={16} /> : <Bot size={16} />}
                  </div>
                  <div className="flex-1 space-y-2">
                    <div className="flex items-center gap-3">
                      <span className={`text-[11px] font-bold uppercase tracking-wider ${msg.role === 'user' ? 'text-slate-500' : 'text-indigo-400'}`}>
                        {msg.role === 'user' ? 'Internal Command' : 'Axiom Engine'}
                      </span>
                      <span className="h-[1px] flex-1 bg-white/5"></span>
                    </div>
                    <div className="prose prose-invert max-w-none text-slate-200">
                      <ReactMarkdown remarkPlugins={[remarkGfm]}>{msg.content}</ReactMarkdown>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          )}

          {currentView === 'ledger' && (
            <div className="max-w-6xl mx-auto space-y-6">
              <h2 className="text-2xl font-bold flex items-center gap-3">
                General Ledger
                <span className="text-xs bg-white/5 border border-white/10 px-2 py-0.5 rounded text-slate-500 font-mono">live_feed</span>
              </h2>
              <table className="w-full text-left border-collapse">
                <thead>
                  <tr className="text-[10px] uppercase font-bold text-slate-500 border-b border-white/5">
                    <th className="py-4">Date</th>
                    <th>Reference</th>
                    <th>Description</th>
                    <th className="text-right">Action</th>
                  </tr>
                </thead>
                <tbody className="text-sm">
                  {ledgerData.length > 0 ? ledgerData.map((e, idx) => (
                    <tr key={idx} className="border-b border-white/5 hover:bg-white/[0.02] group">
                      <td className="py-4 text-slate-400">{e.date}</td>
                      <td className="mono text-indigo-400">{e.ref || '---'}</td>
                      <td>{e.desc}</td>
                      <td className="text-right">
                         <button className="opacity-0 group-hover:opacity-100 transition-opacity text-indigo-500 text-xs font-bold">VIEW MAP</button>
                      </td>
                    </tr>
                  )) : (
                    <tr><td colSpan={4} className="py-20 text-center text-slate-600 italic">No ledger entries recorded for this session.</td></tr>
                  )}
                </tbody>
              </table>
            </div>
          )}

          {currentView === 'invoices' && (
            <div className="max-w-6xl mx-auto space-y-6">
               <h2 className="text-2xl font-bold flex items-center gap-3">Manage Invoices</h2>
               <div className="grid grid-cols-3 gap-6 mb-8">
                  <div className="stat-card border-none bg-indigo-600/10">
                     <p className="text-xs text-indigo-400 font-bold mb-1">Total Sales</p>
                     <p className="text-2xl font-bold">₹{summary.revenue.toLocaleString()}</p>
                  </div>
                  <div className="stat-card">
                     <p className="text-xs text-slate-500 font-bold mb-1">Pending Approval</p>
                     <p className="text-2xl font-bold">{summary.pending_invoices}</p>
                  </div>
               </div>
               <div className="space-y-4">
                  {invoiceData.map((inv, idx) => (
                    <div key={idx} className="glass-card p-4 flex items-center justify-between hover:border-indigo-500/30 transition-all cursor-pointer">
                       <div className="flex items-center gap-4">
                          <div className={`p-2 rounded-lg ${inv.type === 'sale' ? 'bg-emerald-500/10 text-emerald-500' : 'bg-blue-500/10 text-blue-500'}`}>
                             {inv.type === 'sale' ? <BarChart3 size={18} /> : <FileText size={18} />}
                          </div>
                          <div>
                             <p className="font-bold">{inv.number}</p>
                             <p className="text-[10px] text-slate-500 uppercase">{inv.date}</p>
                          </div>
                       </div>
                       <div className="text-right">
                          <p className="font-bold">₹{inv.amount.toLocaleString()}</p>
                          <span className={`text-[9px] font-bold px-2 py-0.5 rounded uppercase border ${inv.status === 'paid' ? 'bg-emerald-500/10 text-emerald-500 border-emerald-500/20' : 'bg-amber-500/10 text-amber-500 border-amber-500/20'}`}>
                             {inv.status}
                          </span>
                       </div>
                    </div>
                  ))}
               </div>
            </div>
          )}

          <div className="h-24"></div>
        </main>

        {/* Actionable Footer */}
        <footer className="absolute bottom-8 left-1/2 -translate-x-1/2 w-full max-w-4xl px-8">
          <div className="command-bar rounded-2xl p-2 flex items-center gap-2 shadow-2xl">
            <input type="file" ref={fileInputRef} onChange={handleFileUpload} className="hidden" accept="image/*,.pdf" />
            <button onClick={() => fileInputRef.current?.click()} className="p-3 text-slate-500 hover:text-white transition-colors"><FileText size={20} /></button>
            <input
              type="text"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={(e) => e.key === 'Enter' && handleSend()}
              placeholder="Deploy command (e.g. 'Query unpaid invoices', 'Mark #INV-001 as paid')"
              className="w-full bg-transparent border-none rounded-xl p-3 px-4 focus:ring-0 text-slate-100 placeholder:text-slate-600 text-sm mono"
            />
            <button onClick={() => handleSend()} disabled={isStreaming} className="p-3 bg-indigo-600 text-white rounded-xl hover:bg-indigo-500 transition-all shadow-lg shadow-indigo-500/20">
              <Send size={20} />
            </button>
          </div>
        </footer>
      </section>

      {/* ── Right Status Feed ── */}
      <aside className="context-panel flex flex-col p-6">
          <h2 className="text-[10px] font-bold uppercase tracking-widest text-slate-600 mb-6">Realtime Workflow</h2>
          <div className="space-y-6">
             <div className="stat-card bg-emerald-500/5 border-emerald-500/10">
                <div className="flex items-center gap-2 text-emerald-500 mb-2">
                   <CheckCircle2 size={14} />
                   <span className="text-[10px] font-bold uppercase">Compliance Alert</span>
                </div>
                <p className="text-xs text-slate-400">All GST returns for Q3 processed.</p>
             </div>
             
             <div className="space-y-4">
                <p className="text-[10px] font-bold uppercase text-slate-500">Suggested Actions</p>
                {['Export Trial Balance', 'Summary for CEO', 'Run Tax Audit'].map(act => (
                  <button key={act} onClick={() => handleSend(act)} className="w-full text-left p-3 rounded-lg border border-white/5 text-[11px] font-semibold text-slate-400 hover:bg-indigo-600 hover:text-white transition-all flex items-center justify-between group">
                    {act}
                    <ChevronRight size={14} className="opacity-0 group-hover:opacity-100 transition-opacity" />
                  </button>
                ))}
             </div>
          </div>
      </aside>

    </div>
  );
};
