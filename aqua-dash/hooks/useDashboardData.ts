'use client';

import { useCallback, useEffect, useRef, useState } from 'react';

import { fetchDashboardSnapshot, saveDashboardSettings } from '@/adapters/http/dashboardClient';
import type { DashboardSnapshot, SystemSettings } from '@/domain/aquatrack';

const EMPTY_SNAPSHOT: DashboardSnapshot = {
  live: null,
  history: [],
  analytics: null,
  settings: null,
  incidents: [],
};

export function useDashboardData(pollInterval = 2000) {
  const [snapshot, setSnapshot] = useState<DashboardSnapshot>(EMPTY_SNAPSHOT);
  const [settings, setSettings] = useState<SystemSettings | null>(null);
  const [saving, setSaving] = useState(false);
  const isSettingsModalOpenRef = useRef(false);

  const setSettingsModalOpen = useCallback((isOpen: boolean) => {
    isSettingsModalOpenRef.current = isOpen;
  }, []);

  const refresh = useCallback(async () => {
    try {
      const nextSnapshot = await fetchDashboardSnapshot();
      setSnapshot(nextSnapshot);

      if (nextSnapshot.settings && !isSettingsModalOpenRef.current) {
        setSettings(nextSnapshot.settings);
      }
    } catch (error) {
      console.error('Fetch error:', error);
    }
  }, []);

  const updateSettings = useCallback(async (nextSettings: SystemSettings) => {
    setSaving(true);

    try {
      await saveDashboardSettings(nextSettings);
      setSettings(nextSettings);
    } catch (error) {
      console.error('Update error:', error);
      throw error;
    } finally {
      setSaving(false);
    }
  }, []);

  useEffect(() => {
    const initialTimer = setTimeout(() => {
      void refresh();
    }, 0);
    const timer = setInterval(() => {
      void refresh();
    }, pollInterval);

    return () => {
      clearTimeout(initialTimer);
      clearInterval(timer);
    };
  }, [pollInterval, refresh]);

  return {
    snapshot,
    settings,
    saving,
    refresh,
    updateSettings,
    setSettingsModalOpen,
  };
}
