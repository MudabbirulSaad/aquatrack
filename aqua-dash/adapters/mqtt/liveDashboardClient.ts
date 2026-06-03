import mqtt from 'mqtt';

import type { Incident, IncidentSeverity, IncidentType, SensorReading, SystemSettings, TelemetryHistoryPoint } from '@/domain/aquatrack';

const MQTT_URL = process.env.NEXT_PUBLIC_MQTT_URL || 'ws://127.0.0.1:9001';
const MQTT_TOPIC_PREFIX = (process.env.NEXT_PUBLIC_MQTT_TOPIC_PREFIX || 'aquatrack').replace(/^\/+|\/+$/g, '');

export type LiveDashboardConnectionState = 'connecting' | 'connected' | 'reconnecting' | 'offline';

export type LiveDashboardUpdate =
  | { kind: 'connection'; state: LiveDashboardConnectionState }
  | { kind: 'telemetry'; live: SensorReading; historyPoint: TelemetryHistoryPoint }
  | { kind: 'status'; settingsPatch: Pick<SystemSettings, 'manual_mode' | 'dht_status' | 'water_status'> }
  | { kind: 'incident'; incident: Incident };

export interface LiveDashboardClient {
  subscribe(onUpdate: (update: LiveDashboardUpdate) => void): () => void;
}

export function createLiveDashboardClient(): LiveDashboardClient {
  return new MqttLiveDashboardClient(MQTT_URL, MQTT_TOPIC_PREFIX);
}

class MqttLiveDashboardClient implements LiveDashboardClient {
  constructor(
    private readonly url: string,
    private readonly topicPrefix: string,
  ) {}

  subscribe(onUpdate: (update: LiveDashboardUpdate) => void): () => void {
    const client = mqtt.connect(this.url, {
      clean: true,
      clientId: `aquatrack-dashboard-${Math.random().toString(16).slice(2)}`,
      connectTimeout: 5000,
      keepalive: 30,
      reconnectPeriod: 2000,
    });

    const topics = [
      this.topic('telemetry'),
      this.topic('status'),
      this.topic('incidents'),
    ];

    onUpdate({ kind: 'connection', state: 'connecting' });

    client.on('connect', () => {
      onUpdate({ kind: 'connection', state: 'connected' });
      client.subscribe(topics, { qos: 0 });
    });

    client.on('reconnect', () => {
      onUpdate({ kind: 'connection', state: 'reconnecting' });
    });

    client.on('offline', () => {
      onUpdate({ kind: 'connection', state: 'offline' });
    });

    client.on('error', () => {
      onUpdate({ kind: 'connection', state: 'offline' });
    });

    client.on('message', (topic, payload) => {
      const update = this.toLiveUpdate(topic, payload);
      if (update) {
        onUpdate(update);
      }
    });

    return () => {
      client.end(true);
    };
  }

  private toLiveUpdate(topic: string, payload: Buffer): LiveDashboardUpdate | null {
    const topicName = topic.replace(`${this.topicPrefix}/`, '');
    const message = parseJsonPayload(payload);

    if (!message) {
      return null;
    }

    if (topicName === 'telemetry') {
      return telemetryUpdate(message);
    }

    if (topicName === 'status') {
      return statusUpdate(message);
    }

    if (topicName === 'incidents') {
      return incidentUpdate(message);
    }

    return null;
  }

  private topic(name: string): string {
    return `${this.topicPrefix}/${name}`;
  }
}

function parseJsonPayload(payload: Buffer): Record<string, unknown> | null {
  try {
    const value = JSON.parse(payload.toString());
    return isRecord(value) ? value : null;
  } catch {
    return null;
  }
}

function telemetryUpdate(message: Record<string, unknown>): LiveDashboardUpdate | null {
  const temperature = numberValue(message.temperature);
  const humidity = numberValue(message.humidity);
  const waterLevel = numberValue(message.water_level);

  if (temperature === null || humidity === null || waterLevel === null) {
    return null;
  }

  const timestamp = formatTimestamp(message.timestamp);
  const water_level = Math.round(waterLevel);

  return {
    kind: 'telemetry',
    live: {
      temperature,
      humidity,
      water_level,
      timestamp,
    },
    historyPoint: {
      temperature,
      water_level,
      timestamp,
    },
  };
}

function statusUpdate(message: Record<string, unknown>): LiveDashboardUpdate {
  return {
    kind: 'status',
    settingsPatch: {
      manual_mode: booleanValue(message.manual_mode),
      dht_status: booleanValue(message.dht_ok),
      water_status: booleanValue(message.water_ok),
    },
  };
}

function incidentUpdate(message: Record<string, unknown>): LiveDashboardUpdate | null {
  const type = stringValue(message.type);
  const severity = stringValue(message.severity);
  const messageText = stringValue(message.message);

  if (!type || !severity || !messageText) {
    return null;
  }

  const timestamp = formatTimestamp(message.timestamp);

  return {
    kind: 'incident',
    incident: {
      id: `mqtt-${String(message.timestamp ?? Date.now())}-${messageText}`,
      type: incidentType(type),
      severity: incidentSeverity(severity),
      message: messageText,
      timestamp,
    },
  };
}

function numberValue(value: unknown): number | null {
  const number = typeof value === 'number' ? value : Number(value);
  return Number.isFinite(number) ? number : null;
}

function stringValue(value: unknown): string | null {
  return typeof value === 'string' && value.trim() ? value : null;
}

function booleanValue(value: unknown): boolean {
  return value === true || value === 'true' || value === 1 || value === '1';
}

function formatTimestamp(value: unknown): string {
  if (typeof value === 'number' && Number.isFinite(value)) {
    return new Date(value * 1000).toLocaleTimeString();
  }

  if (typeof value === 'string' && value.trim()) {
    return value;
  }

  return new Date().toLocaleTimeString();
}

function incidentType(value: string): IncidentType {
  return ['alert', 'info', 'system', 'hardware'].includes(value) ? value as IncidentType : 'system';
}

function incidentSeverity(value: string): IncidentSeverity {
  return ['low', 'medium', 'high', 'critical'].includes(value) ? value as IncidentSeverity : 'medium';
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return Boolean(value) && typeof value === 'object' && !Array.isArray(value);
}
