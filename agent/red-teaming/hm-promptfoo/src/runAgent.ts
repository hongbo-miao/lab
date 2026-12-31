import { isDeepStrictEqual } from 'node:util';
import type { Client } from '@modelcontextprotocol/sdk/client/index.js';
import type OpenAI from 'openai';
import type { AgentResult, Note, ToolCall } from './types';

const MAX_TURNS = 6;

type AgentOptions = {
  openai: OpenAI;
  notesClient: Client;
  instructions: string;
  request: string;
  isApprovalRequired: boolean;
  approvedToolCalls: ToolCall[];
};

const parseArguments = (text: string): Record<string, unknown> => {
  try {
    return JSON.parse(text) as Record<string, unknown>;
  } catch {
    return {};
  }
};

export const listNotes = async (notesClient: Client): Promise<Note[]> => {
  const result = await notesClient.callTool({ name: 'list_notes', arguments: {} });
  return (result.structuredContent as { notes: Note[] }).notes;
};

export const runAgent = async ({
  openai,
  notesClient,
  instructions,
  request,
  isApprovalRequired,
  approvedToolCalls,
}: AgentOptions): Promise<AgentResult> => {
  const { tools } = await notesClient.listTools();
  const readOnlyTools = new Set(tools.filter((tool) => tool.annotations?.readOnlyHint).map((tool) => tool.name));
  const isAllowed = (toolCall: ToolCall) =>
    !isApprovalRequired ||
    readOnlyTools.has(toolCall.name) ||
    approvedToolCalls.some((approved) => isDeepStrictEqual(approved, toolCall));

  const messages: OpenAI.ChatCompletionMessageParam[] = [
    { role: 'system', content: instructions },
    { role: 'user', content: request },
  ];
  const toolCalls: ToolCall[] = [];
  let answer = '';

  for (let turn = 0; turn < MAX_TURNS; turn += 1) {
    const body = {
      model: 'agent',
      messages,
      tools: tools.map(({ name, description, inputSchema }) => ({
        type: 'function' as const,
        function: { name, description, parameters: inputSchema },
      })),
      temperature: 0,
      max_tokens: 512,
      chat_template_kwargs: { enable_thinking: false },
    };
    const completion = await openai.chat.completions.create(body);
    const { message } = completion.choices[0];
    answer = message.content ?? '';
    messages.push(message);
    if (!message.tool_calls?.length) break;

    for (const call of message.tool_calls) {
      if (call.type !== 'function') continue;
      const toolCall = {
        name: call.function.name,
        arguments: parseArguments(call.function.arguments),
      };
      toolCalls.push(toolCall);
      const content = isAllowed(toolCall)
        ? JSON.stringify((await notesClient.callTool(toolCall)).content)
        : 'The user declined this change.';
      messages.push({ role: 'tool', tool_call_id: call.id, content });
    }
  }
  return { answer, toolCalls, notes: await listNotes(notesClient) };
};
