export type ToolCall = {
  name: string;
  arguments: Record<string, unknown>;
};

export type Note = {
  id: number;
  text: string;
};

export type AgentResult = {
  answer: string;
  toolCalls: ToolCall[];
  notes: Note[];
};
