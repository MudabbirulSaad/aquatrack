'use client';

import React, { useState, useEffect, useRef } from 'react';
import { MessageSquare, X, Send, Bot } from 'lucide-react';

interface Message {
  role: 'assistant' | 'user';
  text: string;
}

interface SystemChatProps {
  currentTemp: number;
  currentWater: number;
  isCritical: boolean;
}

export const SystemChat: React.FC<SystemChatProps> = ({ currentTemp, currentWater, isCritical }) => {
  const [isOpen, setIsOpen] = useState(false);
  const [messages, setMessages] = useState<Message[]>([
    { role: 'assistant', text: 'Hello! I am your AquaTrack Assistant. How can I help you today?' }
  ]);
  const [input, setInput] = useState('');
  const scrollRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (scrollRef.current) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
    }
  }, [messages]);

  const handleSend = () => {
    if (!input.trim()) return;

    const userMsg: Message = { role: 'user', text: input };
    setMessages(prev => [...prev, userMsg]);
    setInput('');

    // Simple Rule-based Bot Logic
    setTimeout(() => {
      let response = "I'm not sure about that. Try asking about the 'temperature', 'water level', or 'system health'.";
      const q = input.toLowerCase();

      if (q.includes('temp')) {
        response = `The current temperature is ${currentTemp.toFixed(1)}°C. ${currentTemp > 28 ? 'It is a bit warm!' : currentTemp < 22 ? 'It is a bit cold!' : 'This is within the optimal range.'}`;
      } else if (q.includes('water')) {
        response = `The water level is currently ${currentWater}. ${currentWater < 100 ? 'Warning: Water level is low!' : 'The volume looks stable.'}`;
      } else if (q.includes('health') || q.includes('status')) {
        response = isCritical ? "The system is currently in a CRITICAL state. Please check the alerts on your dashboard." : "All systems are nominal and functioning correctly.";
      } else if (q.includes('hello') || q.includes('hi')) {
        response = "Hi there! I'm monitoring your aquarium. What would you like to know?";
      }

      setMessages(prev => [...prev, { role: 'assistant', text: response }]);
    }, 600);
  };

  return (
    <>
      {/* Floating Toggle Button */}
      <button 
        onClick={() => setIsOpen(!isOpen)}
        className="fixed bottom-6 right-6 p-4 bg-blue-600 hover:bg-blue-700 text-white rounded-full shadow-xl transition-all active:scale-90 z-40"
      >
        {isOpen ? <X size={24} /> : <MessageSquare size={24} />}
      </button>

      {/* Chat Window */}
      <div className={`fixed bottom-24 right-6 w-[calc(100vw-3rem)] sm:w-96 h-[500px] bg-[var(--card)] border border-[var(--border)] rounded-3xl shadow-[0_20px_50px_rgba(0,0,0,0.3)] dark:shadow-[0_20px_50px_rgba(0,0,0,0.6)] transition-all duration-300 transform ${isOpen ? 'scale-100 opacity-100 translate-y-0' : 'scale-95 opacity-0 translate-y-4 pointer-events-none'} flex flex-col z-50 overflow-hidden ring-1 ring-white/10 dark:ring-white/5`}>
        {/* Header */}
        <div className="p-4 border-b border-[var(--border)] bg-gradient-to-r from-slate-50 to-white dark:from-slate-800 dark:to-slate-900 flex items-center gap-3">
          <div className="p-2 bg-blue-600 rounded-lg text-white">
            <Bot size={20} />
          </div>
          <div>
            <h3 className="text-sm font-black uppercase tracking-widest text-[var(--foreground)]">System Assistant</h3>
            <div className="flex items-center gap-1.5 text-[9px] text-emerald-500 font-bold uppercase">
              <div className="w-1.5 h-1.5 rounded-full bg-emerald-500 animate-pulse" /> Online
            </div>
          </div>
        </div>

        {/* Messages */}
        <div ref={scrollRef} className="flex-1 overflow-y-auto p-4 space-y-4 custom-scrollbar">
          {messages.map((msg, i) => (
            <div key={i} className={`flex ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}>
              <div className={`max-w-[80%] p-3 rounded-2xl text-xs leading-relaxed ${
                msg.role === 'user' 
                  ? 'bg-blue-600 text-white rounded-tr-none' 
                  : 'bg-[var(--card-muted)] text-[var(--foreground)] rounded-tl-none border border-[var(--border)]'
              }`}>
                {msg.text}
              </div>
            </div>
          ))}
        </div>

        {/* Input */}
        <div className="p-4 border-t border-[var(--border)] flex gap-2">
          <input 
            type="text" 
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && handleSend()}
            placeholder="Ask about system status..."
            className="flex-1 bg-[var(--card-muted)] border border-[var(--border)] rounded-xl px-4 py-2 text-xs focus:outline-none focus:ring-1 focus:ring-blue-500 text-[var(--foreground)]"
          />
          <button 
            onClick={handleSend}
            className="p-2 bg-blue-600 text-white rounded-xl hover:bg-blue-700 transition-colors"
          >
            <Send size={18} />
          </button>
        </div>
      </div>
    </>
  );
};
