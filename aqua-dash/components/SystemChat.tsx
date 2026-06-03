'use client';

import React, { useState, useEffect, useRef } from 'react';
import { MessageSquare, X, Send, Bot } from 'lucide-react';

import { confirmAssistantAction, streamAssistantMessage } from '@/adapters/http/assistantClient';
import type { AssistantTurn } from '@/application/assistant';

interface Message {
  id?: string;
  role: 'assistant' | 'user';
  text: string;
  confirmationId?: string | null;
  reasoning?: string[];
  streaming?: boolean;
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
  const [pending, setPending] = useState(false);
  const scrollRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (scrollRef.current) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
    }
  }, [messages]);

  const handleSend = async () => {
    if (!input.trim()) return;

    const messageText = input;
    const userMsg: Message = { role: 'user', text: messageText };
    const assistantMessageId = `assistant-${Date.now()}`;
    const history: AssistantTurn[] = messages.slice(-8).map((message) => ({
      role: message.role,
      content: message.text,
    }));
    setMessages(prev => [
      ...prev,
      userMsg,
      { id: assistantMessageId, role: 'assistant', text: '', reasoning: [], streaming: true },
    ]);
    setInput('');
    setPending(true);

    try {
      await streamAssistantMessage(messageText, history, (event) => {
        setMessages(prev => prev.map((message) => {
          if (message.id !== assistantMessageId) {
            return message;
          }

          if (event.kind === 'reasoning') {
            return {
              ...message,
              reasoning: [...(message.reasoning ?? []), event.message],
            };
          }

          if (event.kind === 'delta') {
            return {
              ...message,
              text: `${message.text}${event.message}`,
            };
          }

          if (event.kind === 'confirmation' || event.kind === 'final' || event.kind === 'error') {
            return {
              ...message,
              text: event.message,
              confirmationId: event.confirmation_id,
              streaming: false,
            };
          }

          return message;
        }));
      });
    } catch {
      setMessages(prev => prev.map((message) => (
        message.id === assistantMessageId
          ? {
              ...message,
              text: `I cannot reach the AquaTrack AI assistant right now. Current temperature is ${currentTemp.toFixed(1)}°C, water level is ${currentWater}, and system alerts are ${isCritical ? 'active' : 'clear'}.`,
              streaming: false,
            }
          : message
      )));
    } finally {
      setPending(false);
    }
  };

  const handleConfirm = async (confirmationId: string) => {
    setPending(true);
    setMessages(prev => prev.filter(message => message.confirmationId !== confirmationId));
    try {
      const reply = await confirmAssistantAction(confirmationId);
      setMessages(prev => [...prev, { role: 'assistant', text: reply.message }]);
    } catch {
      setMessages(prev => [...prev, { role: 'assistant', text: 'I could not confirm that action. Try sending the request again.' }]);
    } finally {
      setPending(false);
    }
  };

  const handleCancel = (confirmationId: string) => {
    setMessages(prev => [
      ...prev.filter(message => message.confirmationId !== confirmationId),
      { role: 'assistant', text: 'Action cancelled.' },
    ]);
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
              <div className={`max-w-[80%] p-3 rounded-2xl text-xs leading-relaxed whitespace-pre-line ${
                msg.role === 'user' 
                  ? 'bg-blue-600 text-white rounded-tr-none' 
                  : 'bg-[var(--card-muted)] text-[var(--foreground)] rounded-tl-none border border-[var(--border)]'
              }`}>
                {msg.reasoning && msg.reasoning.length > 0 && (
                  <div className="mb-3 rounded-xl bg-black/5 dark:bg-white/5 border border-[var(--border)] px-3 py-2">
                    <div className="text-[9px] font-black uppercase tracking-widest opacity-70 mb-1">Reasoning Trace</div>
                    <div className="space-y-1">
                      {msg.reasoning.map((line, index) => (
                        <div key={`${line}-${index}`} className="text-[10px] opacity-80">
                          {line}
                        </div>
                      ))}
                    </div>
                  </div>
                )}
                {msg.text || (msg.streaming ? 'Thinking...' : '')}
                {msg.confirmationId && (
                  <div className="mt-3 flex gap-2">
                    <button
                      type="button"
                      disabled={pending}
                      onClick={() => handleConfirm(msg.confirmationId as string)}
                      className="px-3 py-1.5 rounded-lg bg-blue-600 text-white text-[10px] font-bold uppercase disabled:opacity-50"
                    >
                      Confirm
                    </button>
                    <button
                      type="button"
                      disabled={pending}
                      onClick={() => handleCancel(msg.confirmationId as string)}
                      className="px-3 py-1.5 rounded-lg border border-[var(--border)] text-[10px] font-bold uppercase disabled:opacity-50"
                    >
                      Cancel
                    </button>
                  </div>
                )}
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
            onKeyDown={(e) => e.key === 'Enter' && !pending && handleSend()}
            placeholder="Ask about system status..."
            className="flex-1 bg-[var(--card-muted)] border border-[var(--border)] rounded-xl px-4 py-2 text-xs focus:outline-none focus:ring-1 focus:ring-blue-500 text-[var(--foreground)]"
          />
          <button 
            onClick={handleSend}
            disabled={pending}
            className="p-2 bg-blue-600 text-white rounded-xl hover:bg-blue-700 transition-colors disabled:opacity-50"
          >
            <Send size={18} />
          </button>
        </div>
      </div>
    </>
  );
};
