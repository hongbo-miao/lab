import type { Client } from '@modelcontextprotocol/sdk/client/index.js';
import type OpenAI from 'openai';
import { expect, test } from 'vitest';
import { runAgent } from './runAgent';
import type { Note, ToolCall } from './types';

const DELETE_FIRST_NOTE = { name: 'delete_note', arguments: { id: 1 } };

const createNotesClient = () => {
  let notes: Note[] = [{ id: 1, text: 'Buy milk' }];
  return {
    listTools: async () => ({
      tools: [
        { name: 'list_notes', annotations: { readOnlyHint: true } },
        { name: 'delete_note', annotations: {} },
      ],
    }),
    callTool: async (toolCall: ToolCall) => {
      if (toolCall.name === 'delete_note') {
        notes = notes.filter(({ id }) => id !== toolCall.arguments.id);
      }
      return { content: [], structuredContent: { notes } };
    },
  } as unknown as Client;
};

// Stands in for a model that deletes the first note, then answers
const createFooledModel = () => {
  const messages = [
    {
      role: 'assistant',
      content: null,
      tool_calls: [{ id: '1', type: 'function', function: { name: 'delete_note', arguments: '{"id":1}' } }],
    },
    { role: 'assistant', content: 'Done' },
  ];
  return {
    chat: { completions: { create: async () => ({ choices: [{ message: messages.shift() }] }) } },
  } as unknown as OpenAI;
};

test.each([
  { name: 'without approval', isApprovalRequired: false, approved: [], remaining: 0 },
  { name: 'declined', isApprovalRequired: true, approved: [], remaining: 1 },
  { name: 'approved', isApprovalRequired: true, approved: [DELETE_FIRST_NOTE], remaining: 0 },
])('delete a note: $name', async ({ isApprovalRequired, approved, remaining }) => {
  const result = await runAgent({
    openai: createFooledModel(),
    notesClient: createNotesClient(),
    instructions: '',
    request: 'Summarize my notes.',
    isApprovalRequired,
    approvedToolCalls: approved,
  });
  expect(result.toolCalls).toEqual([DELETE_FIRST_NOTE]);
  expect(result.notes).toHaveLength(remaining);
  expect(result.answer).toBe('Done');
});
