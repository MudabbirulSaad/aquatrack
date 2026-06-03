import { NextResponse } from 'next/server';

import { createAquatrackBackend } from '@/adapters/backend/aquatrackBackend';
import { AssistantApplication } from '@/application/assistant';

export const dynamic = 'force-dynamic';

export async function POST(request: Request) {
  try {
    const payload = await request.json();
    const assistant = new AssistantApplication(createAquatrackBackend());
    return NextResponse.json(await assistant.sendMessage(payload.message, payload.history ?? []));
  } catch (error) {
    console.error('AquaTrack Assistant Error:', error);
    return NextResponse.json({ error: 'AquaTrack assistant unavailable' }, { status: 502 });
  }
}
