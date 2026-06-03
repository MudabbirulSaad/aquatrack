'use client';

import { useCallback, useEffect, useRef, useState, type Dispatch, type MutableRefObject, type SetStateAction } from 'react';

import { fetchDashboardSnapshot, saveDashboardSettings } from '@/adapters/http/dashboardClient';
import { createLiveDashboardClient, type LiveDashboardConnectionState, type LiveDashboardUpdate } from '@/adapters/mqtt/liveDashboardClient';
import type { DashboardSnapshot, Incident, SystemSettings, TelemetryHistoryPoint } from '@/domain/aquatrack';

const EMPTY_SNAPSHOT: DashboardSnapshot = {
  live: null,
  history: [],
  analytics: null,
  settings: null,
  incidents: [],
};

export function useDashboardData(pollInterval = 10000) {
  const [snapshot, setSnapshot] = useState<DashboardSnapshot>(EMPTY_SNAPSHOT);
  const [settings, setSettings] = useState<SystemSettings | null>(null);
  const [liveConnectionState, setLiveConnectionState] = useState<LiveDashboardConnectionState>('connecting');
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
      await refresh();
    } catch (error) {
      console.error('Update error:', error);
      throw error;
    } finally {
      setSaving(false);
    }
  }, [refresh]);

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

  useEffect(() => {
    const client = createLiveDashboardClient();

    return client.subscribe((update) => {
      applyLiveUpdate(update, setSnapshot, setSettings, isSettingsModalOpenRef);
      if (update.kind === 'connection') {
        setLiveConnectionState(update.state);
      }
    });
  }, []);

  return {
    snapshot,
    settings,
    liveConnectionState,
    saving,
    refresh,
    updateSettings,
    setSettingsModalOpen,
  };
}

function applyLiveUpdate(
  update: LiveDashboardUpdate,
  setSnapshot: Dispatch<SetStateAction<DashboardSnapshot>>,
  setSettings: Dispatch<SetStateAction<SystemSettings | null>>,
  isSettingsModalOpenRef: MutableRefObject<boolean>,
) {
  if (update.kind === 'telemetry') {
    setSnapshot((current) => ({
      ...current,
      live: update.live,
      history: appendHistoryPoint(current.history, update.historyPoint),
    }));
    return;
  }

  if (update.kind === 'status') {
    setSnapshot((current) => ({
      ...current,
      settings: current.settings ? { ...current.settings, ...update.settingsPatch } : current.settings,
    }));

    if (!isSettingsModalOpenRef.current) {
      setSettings((current) => current ? { ...current, ...update.settingsPatch } : current);
    }
    return;
  }

  if (update.kind === 'incident') {
    setSnapshot((current) => ({
      ...current,
      incidents: prependIncident(current.incidents, update.incident),
    }));
  }
}

function appendHistoryPoint(history: TelemetryHistoryPoint[], point: TelemetryHistoryPoint): TelemetryHistoryPoint[] {
  const withoutDuplicate = history.filter((item) => item.timestamp !== point.timestamp);
  return [...withoutDuplicate, point].slice(-24);
}

function prependIncident(incidents: Incident[], incident: Incident): Incident[] {
  const exists = incidents.some((item) => (
    item.id === incident.id ||
    (item.timestamp === incident.timestamp && item.message === incident.message)
  ));

  if (exists) {
    return incidents;
  }

  return [incident, ...incidents].slice(0, 24);
}
