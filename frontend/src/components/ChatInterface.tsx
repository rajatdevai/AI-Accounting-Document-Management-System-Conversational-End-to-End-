import React, { useState, useRef, useEffect } from 'react';
import { Send, Bot, User, Loader2, Coins, FileText } from 'lucide-react';
import { useChatStore } from '../store/chatStore';

export const ChatInterface = () => {
  // Accessing state explicitly to avoid some TS resolution issues
  const messages = useChatStore((state: any) => state.messages);
  const addMessage = useChatStore((state: any) => state.addMessage);
  const updateLastMessage = useChatStore((state: any) => state.updateLastMessage);
  const isStreaming = useChatStore((state: any) => state.isStreaming);
  const setStreaming = useChatStore((state: any) => state.setStreaming);
  const sessionId = useChatStore((state: any) => state.sessionId);
  const setSessionId = useChatStore((state: any) => state.setSessionId);
  const [input, setInput] = useState('');
  const scrollRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    scrollRef.current?.scrollTo(0, scrollRef.current.scrollHeight);
  }, [messages]);

  const handleSend = async () => {
    if (!input.trim() || isStreaming) return;

    const userMsg = input.trim();
    setInput('');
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
              if (dataStr === '[DONE]') {
                setStreaming(false);
                continue;
              }
              try {
                const data = JSON.parse(dataStr);
                if (data.token) updateLastMessage(data.token);
                if (data.session_id) setSessionId(data.session_id);
              } catch (e) { /* partial chunk */ }
            }
          }
        }
      }
    } catch (error) {
      console.error('Chat error:', error);
      setStreaming(false);
    }
  };

  return (
    <div className="flex flex-col h-screen bg-slate-950 text-slate-200">
      {/* Header */}
      <header className="p-4 border-b border-slate-800 bg-slate-900/50 backdrop-blur-md flex items-center justify-between">
        <div className="flex items-center gap-3">
          <div className="p-2 bg-indigo-500 rounded-lg">
            <Coins className="w-5 h-5 text-white" />
          </div>
          <h1 className="text-xl font-bold tracking-tight">FinAI <span className="text-indigo-400 font-normal">Accounting</span></h1>
        </div>
        <div className="flex gap-2 text-xs font-medium text-slate-400">
          <span className="px-2 py-1 bg-emerald-500/10 text-emerald-400 rounded-full border border-emerald-500/20">GST Active</span>
          <span className="px-2 py-1 bg-blue-500/10 text-blue-400 rounded-full border border-blue-500/20">FY 2026-27</span>
        </div>
      </header>

      {/* Messages */}
      <main ref={scrollRef} className="flex-1 overflow-y-auto p-4 space-y-6 scrollbar-thin scrollbar-thumb-slate-800">
        {messages.map((msg: any, i: number) => (
          <div key={i} className={`flex ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}>
            <div className={`max-w-[80%] flex gap-3 ${msg.role === 'user' ? 'flex-row-reverse' : ''}`}>
              <div className={`p-2 rounded-full h-fit ${msg.role === 'user' ? 'bg-indigo-500/20 text-indigo-400' : 'bg-slate-800 text-slate-300'}`}>
                {msg.role === 'user' ? <User size={18} /> : <Bot size={18} />}
              </div>
              <div className={`p-4 rounded-2xl ${msg.role === 'user' ? 'bg-indigo-600 text-white' : 'bg-slate-900 border border-slate-800'}`}>
                <p className="whitespace-pre-wrap leading-relaxed">{msg.content}</p>
                {isStreaming && i === messages.length - 1 && msg.role === 'assistant' && !msg.content && (
                  <Loader2 className="w-4 h-4 animate-spin text-slate-500" />
                )}
              </div>
            </div>
          </div>
        ))}
      </main>

      {/* Input */}
      <footer className="p-4 border-t border-slate-800 bg-slate-900/80 backdrop-blur-xl">
        <div className="max-w-4xl mx-auto flex gap-4">
          <button className="p-3 bg-slate-800 rounded-xl text-slate-400 hover:text-white transition-colors">
            <FileText size={20} />
          </button>
          <div className="flex-1 relative">
            <input
              type="text"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={(e) => e.key === 'Enter' && handleSend()}
              placeholder="Ask anything... 'Create invoice for Rajat', 'Show GST liability'"
              className="w-full bg-slate-800 border-none rounded-xl p-3 px-4 focus:ring-2 focus:ring-indigo-500 transition-all text-slate-100"
            />
            <button
              onClick={handleSend}
              disabled={isStreaming}
              className="absolute right-2 top-1/2 -translate-y-1/2 p-2 bg-indigo-500 text-white rounded-lg hover:bg-indigo-400 disabled:opacity-50 transition-all"
            >
              <Send size={18} />
            </button>
          </div>
        </div>
      </footer>
    </div>
  );
};
