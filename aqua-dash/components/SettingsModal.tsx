'use client';

import React from 'react';
import { X, Settings, Power, Save, RefreshCw, Thermometer, Waves, Bell, Activity } from 'lucide-react';

import type { SystemSettings } from '@/domain/aquatrack';

interface SettingsModalProps {
  isOpen: boolean;
  onClose: () => void;
  settings: SystemSettings | null;
  onSave: (newSettings: SystemSettings) => void;
  isSaving: boolean;
}

export const SettingsModal: React.FC<SettingsModalProps> = ({ 
  isOpen, onClose, settings, onSave, isSaving 
}) => {
  const [localSettings, setLocalSettings] = React.useState<SystemSettings | null>(settings);
  const hasInitializedRef = React.useRef(false);

  React.useEffect(() => {
    if (isOpen) {
      if (!hasInitializedRef.current && settings) {
        setLocalSettings(settings);
        hasInitializedRef.current = true;
      }
    } else {
      hasInitializedRef.current = false;
    }
  }, [isOpen, settings]);

  if (!isOpen || !localSettings) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-end sm:items-center justify-center p-0 sm:p-4 bg-slate-900/40 dark:bg-slate-950/60 backdrop-blur-sm">
      <div className="bg-[var(--card)] text-[var(--foreground)] w-full max-w-lg h-[90vh] sm:h-auto sm:rounded-xl overflow-hidden shadow-2xl border-t sm:border border-[var(--border)] transition-colors duration-300">
        
        <div className="px-6 py-4 border-b border-[var(--border)] flex justify-between items-center bg-slate-50 dark:bg-slate-800/50">
          <h2 className="text-sm font-black uppercase tracking-widest flex items-center gap-2 text-[var(--foreground)]">
            <Settings size={16} className="text-blue-600 dark:text-blue-400" /> System Configuration
          </h2>
          <button onClick={onClose} className="p-1 hover:bg-slate-200 dark:hover:bg-slate-800 rounded-md transition-colors text-slate-400 dark:text-slate-500">
            <X size={18} />
          </button>
        </div>

        <div className="p-6 space-y-8 max-h-[70vh] overflow-y-auto">
          {/* Thresholds Section */}
          <section>
            <h3 className="text-[10px] text-slate-400 dark:text-slate-500 uppercase font-black mb-6 tracking-[0.2em] flex items-center gap-2">
              <Activity size={12} /> Operational Thresholds
            </h3>
            
            <div className="space-y-6">
              {/* Temperature Range */}
              <div className="bg-[var(--card-muted)] p-4 rounded-lg border border-[var(--border)]">
                <div className="flex justify-between text-xs font-bold mb-4 text-slate-600 dark:text-slate-300">
                  <span className="flex items-center gap-2"><Thermometer size={14} /> Temp Alert Range</span>
                  <span className="text-blue-600 dark:text-blue-400 font-mono">
                    {localSettings.temp_min.toFixed(1)}°C - {localSettings.temp_max.toFixed(1)}°C
                  </span>
                </div>
                <div className="grid grid-cols-2 gap-6">
                  <div className="space-y-2">
                    <span className="text-[9px] text-slate-400 dark:text-slate-500 uppercase font-bold">Min Threshold</span>
                    <input 
                      type="range" min="15" max="30" step="0.5"
                      value={localSettings.temp_min}
                      onChange={(e) => setLocalSettings({...localSettings, temp_min: parseFloat(e.target.value)})}
                      className="w-full h-1 bg-slate-200 dark:bg-slate-700 rounded-lg appearance-none cursor-pointer accent-blue-600 dark:accent-blue-400"
                    />
                  </div>
                  <div className="space-y-2">
                    <span className="text-[9px] text-slate-400 dark:text-slate-500 uppercase font-bold">Max Threshold</span>
                    <input 
                      type="range" min="25" max="40" step="0.5"
                      value={localSettings.temp_max}
                      onChange={(e) => setLocalSettings({...localSettings, temp_max: parseFloat(e.target.value)})}
                      className="w-full h-1 bg-slate-200 dark:bg-slate-700 rounded-lg appearance-none cursor-pointer accent-blue-600 dark:accent-blue-400"
                    />
                  </div>
                </div>
              </div>

              {/* Water Level */}
              <div className="bg-[var(--card-muted)] p-4 rounded-lg border border-[var(--border)]">
                <div className="flex justify-between text-xs font-bold mb-4 text-slate-600 dark:text-slate-300">
                  <span className="flex items-center gap-2"><Waves size={14} /> Min Water Level</span>
                  <span className="text-cyan-600 dark:text-cyan-400 font-mono">{localSettings.water_threshold}</span>
                </div>
                <input 
                  type="range" min="0" max="800" step="10"
                  value={localSettings.water_threshold}
                  onChange={(e) => setLocalSettings({...localSettings, water_threshold: parseInt(e.target.value)})}
                  className="w-full h-1 bg-slate-200 dark:bg-slate-700 rounded-lg appearance-none cursor-pointer accent-cyan-600 dark:accent-cyan-400"
                />
              </div>
            </div>
          </section>

          {/* Manual Overrides Section */}
          <section>
            <div className="flex justify-between items-center mb-4">
              <h3 className="text-[10px] text-slate-400 dark:text-slate-500 uppercase font-black tracking-[0.2em] flex items-center gap-2">
                <Power size={12} /> Hardware Overrides
              </h3>
              <button 
                onClick={() => setLocalSettings({...localSettings, manual_mode: !localSettings.manual_mode})}
                className={`px-3 py-1 rounded text-[9px] font-black transition-all border ${localSettings.manual_mode ? 'bg-amber-600 border-amber-600 text-white shadow-sm' : 'bg-[var(--card)] border-[var(--border)] text-slate-400'}`}
              >
                {localSettings.manual_mode ? 'MANUAL ACTIVE' : 'AUTO MODE'}
              </button>
            </div>
            
            <div className={`grid grid-cols-2 gap-4 transition-all duration-300 ${localSettings.manual_mode ? 'opacity-100' : 'opacity-40 pointer-events-none'}`}>
              <button 
                onClick={() => setLocalSettings({...localSettings, manual_led: !localSettings.manual_led})}
                className={`flex flex-col items-center justify-center p-4 rounded-lg border transition-all ${localSettings.manual_led ? 'bg-blue-50 dark:bg-blue-900/20 border-blue-200 dark:border-blue-800 text-blue-700 dark:text-blue-400 shadow-sm' : 'bg-[var(--card)] border-[var(--border)] text-slate-400'}`}
              >
                <Power size={16} className="mb-2" />
                <span className="text-[9px] font-black uppercase tracking-widest">Indicator LED</span>
              </button>
              <button 
                onClick={() => setLocalSettings({...localSettings, manual_buzzer: !localSettings.manual_buzzer})}
                className={`flex flex-col items-center justify-center p-4 rounded-lg border transition-all ${localSettings.manual_buzzer ? 'bg-rose-50 dark:bg-rose-900/20 border-rose-200 dark:border-rose-800 text-rose-700 dark:text-rose-400 shadow-sm' : 'bg-[var(--card)] border-[var(--border)] text-slate-400'}`}
              >
                <Bell size={16} className="mb-2" />
                <span className="text-[9px] font-black uppercase tracking-widest">Alarm Buzzer</span>
              </button>
            </div>
          </section>
        </div>

        <div className="p-4 bg-slate-50 dark:bg-slate-800/50 border-t border-slate-100 dark:border-slate-800">
          <button 
            onClick={() => onSave(localSettings)}
            disabled={isSaving}
            className="w-full py-3 bg-blue-600 hover:bg-blue-700 dark:bg-blue-500 dark:hover:bg-blue-600 text-white rounded-lg font-black text-[10px] uppercase tracking-[0.2em] flex items-center justify-center gap-2 transition-all shadow-md active:scale-[0.98] disabled:opacity-50"
          >
            {isSaving ? <RefreshCw className="animate-spin" size={14} /> : <Save size={14} />}
            Commit System Settings
          </button>
        </div>
      </div>
    </div>
  );
};
