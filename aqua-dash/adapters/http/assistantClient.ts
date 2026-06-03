import type { AssistantReply, AssistantStreamEvent, AssistantTurn } from '@/application/assistant';


export async function sendAssistantMessage(message: string, history: AssistantTurn[]): Promise<AssistantReply> {
  const response = await fetch('/api/assistant/chat', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ message, history }),
  });

  if (!response.ok) {
    throw new Error(`Assistant request failed: ${response.status}`);
  }

  return response.json();
}


export async function streamAssistantMessage(
  message: string,
  history: AssistantTurn[],
  onEvent: (event: AssistantStreamEvent) => void,
): Promise<void> {
  const response = await fetch('/api/assistant/chat/stream', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ message, history }),
  });

  if (!response.ok || !response.body) {
    throw new Error(`Assistant stream failed: ${response.status}`);
  }

  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = '';

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;

    buffer += decoder.decode(value, { stream: true });
    const lines = buffer.split('\n');
    buffer = lines.pop() ?? '';

    for (const line of lines) {
      const trimmed = line.trim();
      if (trimmed) {
        onEvent(JSON.parse(trimmed) as AssistantStreamEvent);
      }
    }
  }

  const remaining = buffer.trim();
  if (remaining) {
    onEvent(JSON.parse(remaining) as AssistantStreamEvent);
  }
}


export async function confirmAssistantAction(confirmationId: string): Promise<AssistantReply> {
  const response = await fetch('/api/assistant/confirm', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ confirmation_id: confirmationId }),
  });

  if (!response.ok) {
    throw new Error(`Assistant confirmation failed: ${response.status}`);
  }

  return response.json();
}
