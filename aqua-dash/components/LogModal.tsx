'use client';

import React from 'react';
import { X, ClipboardList, Clock, AlertCircle, Info, ShieldCheck, Zap } from 'lucide-react';

import type { Incident } from '@/domain/aquatrack';

interface LogModalProps {
  isOpen: boolean;
  onClose: () => void;
  incidents: Incident[];
}

export const LogModal: React.FC<LogModalProps> = ({ isOpen, onClose, incidents }) => {
  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 z-[60] flex items-center justify-center p-4 bg-slate-900/60 backdrop-blur-md">
      <div className="bg-[var(--card)] text-[var(--foreground)] w-full max-w-2xl h-[80vh] rounded-3xl overflow-hidden shadow-2xl border border-[var(--border)] flex flex-col transition-all animate-in fade-in zoom-in duration-200">
        
        {/* Header */}
        <div className="px-6 py-5 border-b border-[var(--border)] flex justify-between items-center bg-gradient-to-r from-slate-50 to-white dark:from-slate-800 dark:to-slate-900">
          <div className="flex items-center gap-3">
            <div className="p-2 bg-blue-600 text-white rounded-xl shadow-lg shadow-blue-500/20">
              <ClipboardList size={20} />
            </div>
            <div>
              <h2 className="text-base font-black uppercase tracking-widest">System Incident Ledger</h2>
              <p className="text-[10px] text-slate-500 dark:text-slate-400 font-bold uppercase tracking-tight">Full Session Audit Trail</p>
            </div>
          </div>
          <button onClick={onClose} className="p-2 hover:bg-slate-100 dark:hover:bg-slate-800 rounded-full transition-colors text-slate-400">
            <X size={20} />
          </button>
        </div>

        {/* Content */}
        <div className="flex-1 overflow-y-auto p-6 space-y-4 custom-scrollbar">
          {incidents.length === 0 ? (
            <div className="h-full flex flex-col items-center justify-center text-slate-400 space-y-3 opacity-60">
              <ShieldCheck size={48} strokeWidth={1} />
              <p className="text-xs font-bold uppercase tracking-widest">No incidents recorded</p>
            </div>
          ) : (
            incidents.slice().reverse().map((incident) => (
              <div key={incident.id} className="flex gap-4 p-4 rounded-2xl border border-[var(--border)] bg-[var(--card-muted)] hover:border-blue-500/30 transition-colors">
                <div className={`p-2 rounded-xl h-fit ${
                  incident.type === 'alert' ? 'bg-rose-50 text-rose-500 dark:bg-rose-950/20' : 
                  incident.type === 'hardware' ? 'bg-amber-50 text-amber-600 dark:bg-amber-950/20' :
                  incident.type === 'system' ? 'bg-blue-50 text-blue-500 dark:bg-blue-950/20' :
                  'bg-slate-100 text-slate-500 dark:bg-slate-800'
                }`}>
                  {incident.type === 'alert' ? <AlertCircle size={18} /> : 
                   incident.type === 'hardware' ? <Zap size={18} /> : 
                   incident.type === 'system' ? < ShieldCheck size={18} /> : 
                   <Info size={18} />}
                </div>
                <div className="flex-1">
                  <div className="flex justify-between items-start mb-1">
                    <span className={`text-[9px] font-black uppercase tracking-widest ${
                      incident.severity === 'high' ? 'text-rose-500' : 
                      incident.severity === 'medium' ? 'text-amber-500' : 'text-blue-500'
                    }`}>
                      {incident.type} level: {incident.severity}
                    </span>
                    <span className="text-[10px] text-slate-400 font-mono flex items-center gap-1">
                      <Clock size={10} /> {incident.timestamp}
                    </span>
                  </div>
                  <p className="text-sm font-medium leading-relaxed text-[var(--foreground)]">{incident.message}</p>
                </div>
              </div>
            ))
          )}
        </div>

        {/* Footer */}
        <div className="px-6 py-4 border-t border-[var(--border)] bg-slate-50 dark:bg-slate-800/30 text-center">
          <p className="text-[9px] text-slate-400 font-bold uppercase tracking-widest">End of Audit Log — AquaTrack Edge Protocol V1.2</p>
        </div>
      </div>
    </div>
  );
};
