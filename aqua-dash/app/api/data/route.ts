import { NextResponse } from 'next/server';

import { DashboardApplication } from '@/application/dashboard';
import { createAquatrackBackend } from '@/adapters/backend/aquatrackBackend';

export const dynamic = 'force-dynamic';

export async function GET() {
  try {
    const dashboard = createDashboardApplication();
    return NextResponse.json(await dashboard.getSnapshot());
  } catch (error) {
    console.error('AquaTrack Backend Error:', error);
    return NextResponse.json({ error: 'AquaTrack backend unavailable' }, { status: 502 });
  }
}

export async function POST(request: Request) {
  try {
    const dashboard = createDashboardApplication();
    await dashboard.updateSettings(await request.json());
    return NextResponse.json({ success: true });
  } catch (error) {
    console.error('AquaTrack Backend Update Error:', error);
    return NextResponse.json({ error: 'Failed to update system configuration' }, { status: 502 });
  }
}

function createDashboardApplication(): DashboardApplication {
  return new DashboardApplication(createAquatrackBackend());
}
