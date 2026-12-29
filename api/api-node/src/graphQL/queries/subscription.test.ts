import { parse, subscribe } from 'graphql';
import subscriptionSchema from '../schemas/subscriptionSchema.js';

describe('subscription', () => {
  test('ping returns a stream of events', async () => {
    const result = await subscribe({ schema: subscriptionSchema, document: parse('subscription { ping }') });
    expect(result).not.toHaveProperty('errors');
    expect(result).toHaveProperty([Symbol.asyncIterator]);
  });
});
