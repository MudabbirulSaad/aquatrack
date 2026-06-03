import type { DashboardSnapshot, SystemSettings } from '@/domain/aquatrack';

export interface AquaTrackBackend {
  getDashboardSnapshot(): Promise<DashboardSnapshot>;
  updateSystemSettings(settings: SystemSettings): Promise<void>;
}

export class DashboardApplication {
  constructor(private readonly backend: AquaTrackBackend) {}

  getSnapshot(): Promise<DashboardSnapshot> {
    return this.backend.getDashboardSnapshot();
  }

  updateSettings(settings: SystemSettings): Promise<void> {
    return this.backend.updateSystemSettings(settings);
  }
}
