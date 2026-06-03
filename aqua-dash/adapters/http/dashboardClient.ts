import type { DashboardSnapshot, SystemSettings } from '@/domain/aquatrack';

const DASHBOARD_ENDPOINT = '/api/data';

export async function fetchDashboardSnapshot(): Promise<DashboardSnapshot> {
  const response = await fetch(DASHBOARD_ENDPOINT, { cache: 'no-store' });

  if (!response.ok) {
    throw new Error('Dashboard data request failed');
  }

  return response.json();
}

export async function saveDashboardSettings(settings: SystemSettings): Promise<void> {
  const response = await fetch(DASHBOARD_ENDPOINT, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(settings),
  });

  if (!response.ok) {
    throw new Error('Dashboard settings update failed');
  }
}
