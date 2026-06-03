'use client';

import * as React from 'react';
import { Moon, Sun, Monitor } from 'lucide-react';
import { useTheme } from 'next-themes';

export function ThemeToggle() {
  const { theme, setTheme } = useTheme();
  const [mounted, setMounted] = React.useState(false);

  React.useEffect(() => {
    const timer = setTimeout(() => {
      setMounted(true);
    }, 0);

    return () => clearTimeout(timer);
  }, []);

  if (!mounted) {
    return (
      <div className="flex bg-[var(--card-muted)] p-1 rounded-lg border border-[var(--border)] w-[100px] h-[36px]" />
    );
  }

  const themes = [
    { name: 'light', icon: Sun },
    { name: 'dark', icon: Moon },
    { name: 'system', icon: Monitor },
  ];

  return (
    <div className="flex bg-[var(--card-muted)] p-1 rounded-lg border border-[var(--border)] transition-colors">
      {themes.map((t) => {
        const Icon = t.icon;
        const isActive = theme === t.name;
        return (
          <button
            key={t.name}
            onClick={() => setTheme(t.name)}
            className={`p-1.5 rounded-md transition-all ${
              isActive 
                ? 'bg-[var(--card)] text-blue-600 dark:text-blue-400 shadow-sm' 
                : 'text-slate-400 hover:text-slate-600 dark:hover:text-slate-300'
            }`}
            title={`Set ${t.name} theme`}
          >
            <Icon size={14} />
          </button>
        );
      })}
    </div>
  );
}
