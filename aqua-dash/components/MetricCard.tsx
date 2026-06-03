'use client';

import React from 'react';
import { LucideIcon, AlertCircle } from 'lucide-react';

interface MetricCardProps {
  label: string;
  value: number | string | undefined;
  unit?: string;
  icon: LucideIcon;
  colorClass: string;
  subValue?: string;
  alert?: boolean;
  isOffline?: boolean;
}

export const MetricCard: React.FC<MetricCardProps> = ({ 
  label, value, unit, icon: Icon, colorClass, subValue, alert, isOffline 
}) => {
  const formattedValue = typeof value === 'number' ? value.toFixed(1) : value;

  return (
    <div className={`bg-[var(--card)] text-[var(--card-foreground)] p-5 rounded-xl border transition-all duration-300 shadow-sm ${isOffline ? 'border-[var(--border)] opacity-60' : alert ? 'border-amber-400 bg-amber-50/30 dark:bg-amber-950/10' : 'border-[var(--border)]'}`}>
      <div className="flex justify-between items-center mb-4">
        <div className={`p-2 rounded-lg ${isOffline ? 'bg-[var(--card-muted)] text-slate-400' : 'bg-[var(--card-muted)] ' + colorClass}`}>
          <Icon size={18} />
        </div>
        <span className="text-[10px] text-slate-500 dark:text-slate-400 uppercase font-black tracking-widest">{label}</span>
      </div>
      
      <div className="flex items-baseline gap-2">
        <span className="text-4xl font-bold tracking-tight text-[var(--card-foreground)]">
          {isOffline ? '--' : (formattedValue ?? '--')}
        </span>
        {!isOffline && unit && <span className="text-sm text-slate-400 dark:text-slate-500 font-medium uppercase">{unit}</span>}
      </div>

      <div className="mt-4 pt-3 border-t border-[var(--border)] flex items-center justify-between">
        <span className="text-[9px] text-slate-400 dark:text-slate-500 font-bold uppercase truncate max-w-[80%]">
          {isOffline ? 'Hardware Disconnected' : subValue}
        </span>
        {alert && !isOffline && <AlertCircle size={12} className="text-amber-500 animate-pulse" />}
      </div>
    </div>
  );
};
