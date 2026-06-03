export interface AssistantTurn {
  role: 'assistant' | 'user';
  content: string;
}

export interface AssistantReply {
  message: string;
  requires_confirmation: boolean;
  confirmation_id: string | null;
}

export interface AssistantStreamEvent {
  kind: 'reasoning' | 'delta' | 'confirmation' | 'final' | 'error';
  message: string;
  requires_confirmation: boolean;
  confirmation_id: string | null;
}

export interface AssistantBackend {
  sendMessage(message: string, history: AssistantTurn[]): Promise<AssistantReply>;
  confirmAction(confirmationId: string): Promise<AssistantReply>;
}

export class AssistantApplication {
  constructor(private readonly backend: AssistantBackend) {}

  sendMessage(message: string, history: AssistantTurn[]): Promise<AssistantReply> {
    return this.backend.sendMessage(message, history);
  }

  confirmAction(confirmationId: string): Promise<AssistantReply> {
    return this.backend.confirmAction(confirmationId);
  }
}
