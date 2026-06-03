import { NextResponse } from 'next/server';

const EDGE_API_BASE_URL = process.env.AQUATRACK_EDGE_API_URL || 'http://127.0.0.1:8000';

export const dynamic = 'force-dynamic';

export async function POST(request: Request) {
  try {
    const payload = await request.json();
    const response = await fetch(`${EDGE_API_BASE_URL}/api/assistant/chat/stream`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        message: payload.message,
        history: payload.history ?? [],
      }),
    });

    if (!response.ok || !response.body) {
      return NextResponse.json({ error: 'AquaTrack assistant stream unavailable' }, { status: 502 });
    }

    return new Response(response.body, {
      headers: {
        'Content-Type': 'application/x-ndjson',
      },
    });
  } catch (error) {
    console.error('AquaTrack Assistant Stream Error:', error);
    return NextResponse.json({ error: 'AquaTrack assistant stream unavailable' }, { status: 502 });
  }
}
