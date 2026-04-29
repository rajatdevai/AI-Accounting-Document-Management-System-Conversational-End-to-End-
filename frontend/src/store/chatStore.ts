import { create } from 'zustand';
import { persist } from 'zustand/middleware';

interface Message {
  role: 'user' | 'assistant';
  content: string;
}

interface ChatState {
  messages: Message[];
  isStreaming: boolean;
  sessionId: string | null;
  addMessage: (message: Message) => void;
  updateLastMessage: (content: string) => void;
  setStreaming: (status: boolean) => void;
  setSessionId: (id: string) => void;
  clearHistory: () => void;
}

export const useChatStore = create<ChatState>()(
  persist(
    (set) => ({
      messages: [
        { role: 'assistant', content: 'Welcome to **Datavibe Accounting**! I\'m your autonomous AI accounting copilot. How can I help you today?' }
      ],
      isStreaming: false,
      sessionId: null,
      addMessage: (message) => set((state) => ({ messages: [...state.messages, message] })),
      updateLastMessage: (content) => set((state) => {
        const newMessages = [...state.messages];
        if (newMessages.length > 0) {
          newMessages[newMessages.length - 1].content += content;
        }
        return { messages: newMessages };
      }),
      setStreaming: (status) => set({ isStreaming: status }),
      setSessionId: (id) => set({ sessionId: id }),
      clearHistory: () => set({ 
        messages: [{ role: 'assistant', content: 'History cleared. How can I help you now?' }],
        sessionId: null 
      }),
    }),
    {
      name: 'datavibe-chat-storage', // localstorage key
    }
  )
);
