import type { AquaTrackBackend } from '@/application/dashboard';
import type { AssistantBackend, AssistantReply, AssistantTurn } from '@/application/assistant';
import type { DashboardSnapshot, SystemSettings } from '@/domain/aquatrack';

const EDGE_API_BASE_URL = process.env.AQUATRACK_EDGE_API_URL || 'http://127.0.0.1:8000';

export class AquatrackHttpBackend implements AquaTrackBackend, AssistantBackend {
  async getDashboardSnapshot(): Promise<DashboardSnapshot> {
    const response = await fetch(`${EDGE_API_BASE_URL}/api/dashboard`, { cache: 'no-store' });

    if (!response.ok) {
      throw new Error(`AquaTrack backend dashboard request failed: ${response.status}`);
    }

    return response.json();
  }

  async updateSystemSettings(settings: SystemSettings): Promise<void> {
    const response = await fetch(`${EDGE_API_BASE_URL}/api/settings`, {
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(settings),
    });

    if (!response.ok) {
      throw new Error(`AquaTrack backend settings update failed: ${response.status}`);
    }
  }

  async sendMessage(message: string, history: AssistantTurn[]): Promise<AssistantReply> {
    const response = await fetch(`${EDGE_API_BASE_URL}/api/assistant/chat`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ message, history }),
    });

    if (!response.ok) {
      throw new Error(`AquaTrack backend assistant request failed: ${response.status}`);
    }

    return response.json();
  }

  async confirmAction(confirmationId: string): Promise<AssistantReply> {
    const response = await fetch(`${EDGE_API_BASE_URL}/api/assistant/confirm`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ confirmation_id: confirmationId }),
    });

    if (!response.ok) {
      throw new Error(`AquaTrack backend assistant confirmation failed: ${response.status}`);
    }

    return response.json();
  }
}

export function createAquatrackBackend(): AquatrackHttpBackend {
  return new AquatrackHttpBackend();
}
