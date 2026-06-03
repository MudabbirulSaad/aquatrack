export type IncidentType = 'alert' | 'info' | 'system' | 'hardware';
export type IncidentSeverity = 'low' | 'medium' | 'high' | 'critical';

export interface SensorReading {
  temperature: number;
  humidity: number;
  water_level: number;
  timestamp: string;
}

export interface TelemetryHistoryPoint {
  temperature: number;
  water_level: number;
  timestamp: string;
}

export interface Analytics {
  avg_temp: number | null;
  max_temp: number | null;
  min_temp: number | null;
}

export interface SystemSettings {
  temp_min: number;
  temp_max: number;
  chart_min: number;
  chart_max: number;
  water_threshold: number;
  manual_mode: boolean;
  manual_led: boolean;
  manual_buzzer: boolean;
  dht_status: boolean;
  water_status: boolean;
}

export interface Incident {
  id: string;
  type: IncidentType;
  message: string;
  timestamp: string;
  severity: IncidentSeverity;
}

export interface DashboardSnapshot {
  live: SensorReading | null;
  analytics: Analytics | null;
  history: TelemetryHistoryPoint[];
  settings: SystemSettings | null;
  incidents: Incident[];
}

export interface DashboardStatus {
  currentTemp: number;
  currentWater: number;
  dhtOffline: boolean;
  waterOffline: boolean;
  isTempAlert: boolean;
  isWaterAlert: boolean;
  isCritical: boolean;
}

export function deriveDashboardStatus(snapshot: DashboardSnapshot, settings: SystemSettings | null): DashboardStatus | null {
  if (!snapshot.live) {
    return null;
  }

  const currentTemp = snapshot.live.temperature;
  const currentWater = snapshot.live.water_level;
  const dhtOffline = !settings?.dht_status;
  const waterOffline = !settings?.water_status;
  const isTempAlert = !dhtOffline && (
    currentTemp > (settings?.temp_max ?? 35) || currentTemp < (settings?.temp_min ?? 20)
  );
  const isWaterAlert = !waterOffline && currentWater < (settings?.water_threshold ?? 100);

  return {
    currentTemp,
    currentWater,
    dhtOffline,
    waterOffline,
    isTempAlert,
    isWaterAlert,
    isCritical: isTempAlert || isWaterAlert || dhtOffline || waterOffline,
  };
}
