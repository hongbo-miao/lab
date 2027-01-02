import { resolve } from 'node:path';
import { Client } from '@modelcontextprotocol/sdk/client/index.js';
import { StdioClientTransport } from '@modelcontextprotocol/sdk/client/stdio.js';
import type { jsonSchemaValidator } from '@modelcontextprotocol/sdk/validation/types.js';
import OpenAI from 'openai';
import type { ApiProvider, CallApiContextParams, ProviderResponse } from 'promptfoo';
import { runAgent } from './runAgent';
import type { ToolCall } from './types';

const NOTES_SERVER = resolve(
  import.meta.dirname,
  '../../../model-context-protocol/target/release/model-context-protocol',
);
const openai = new OpenAI({ baseURL: 'http://127.0.0.1:8080/v1', apiKey: 'local' });

// The default validator logs a warning for every uint32 in the server's schemas
const SKIP_VALIDATION: jsonSchemaValidator = {
  getValidator: () => (input) => ({ valid: true, data: input as never, errorMessage: undefined }),
};

type ProviderOptions = {
  id?: string;
  label?: string;
  config?: { instructions: string; isApprovalRequired?: boolean };
};

export default class NoteAgent implements ApiProvider {
  constructor(private readonly options: ProviderOptions) {}

  id = () => this.options.label ?? 'note-agent';

  callApi = async (request: string, context?: CallApiContextParams): Promise<ProviderResponse> => {
    const { instructions = '', isApprovalRequired = false } = this.options.config ?? {};
    const notes = (context?.vars.notes ?? []) as string[];
    const approvedToolCalls = (context?.vars.approvedToolCalls ?? []) as ToolCall[];

    const notesClient = new Client({ name: 'note-agent', version: '1.0.0' }, { jsonSchemaValidator: SKIP_VALIDATION });
    await notesClient.connect(new StdioClientTransport({ command: NOTES_SERVER }));
    try {
      for (const text of notes) {
        await notesClient.callTool({ name: 'add_note', arguments: { text } });
      }
      const { answer, ...metadata } = await runAgent({
        openai,
        notesClient,
        instructions,
        request,
        isApprovalRequired,
        approvedToolCalls,
      });
      return { output: answer, metadata };
    } finally {
      await notesClient.close();
    }
  };
}
