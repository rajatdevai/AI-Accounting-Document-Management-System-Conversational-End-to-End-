import { create } from 'zustand';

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
}

export const useChatStore = create<ChatState>((set) => ({
  messages: [
    { role: 'assistant', content: 'Namaste! I am FinAI. How can I help you with your accounting today?' }
  ],
  isStreaming: false,
  sessionId: null,
  addMessage: (message) => set((state) => ({ messages: [...state.messages, message] })),
  updateLastMessage: (content) => set((state) => {
    const newMessages = [...state.messages];
    newMessages[newMessages.length - 1].content += content;
    return { messages: newMessages };
  }),
  setStreaming: (status) => set({ isStreaming: status }),
  setSessionId: (id) => set({ sessionId: id }),
}));
