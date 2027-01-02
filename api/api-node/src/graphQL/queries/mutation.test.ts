import { graphql } from 'graphql';
import updateName from '../../dataSources/postgres/utils/updateName.js';
import applyPermissions from '../permissions/permissions.js';
import schema from '../schemas/schema.js';

vi.mock('../../dataSources/postgres/utils/updateName.js', () => ({ default: vi.fn<typeof updateName>() }));

describe('updateName', () => {
  const guardedSchema = applyPermissions(schema);
  const updateNameMock = vi.mocked(updateName);

  beforeEach(() => {
    updateNameMock.mockReset();
  });

  test('renames the signed-in user', async () => {
    updateNameMock.mockResolvedValue({
      id: '1',
      email: 'jane@example.com',
      password: 'hash',
      first_name: 'Jane',
      last_name: 'Doe',
      bio: null,
      created_at: new Date(0),
      last_login: null,
    });
    const result = await graphql({
      schema: guardedSchema,
      source: 'mutation { updateName(firstName: "Jane", lastName: "Doe") { id name } }',
      contextValue: { myId: '1' },
    });
    expect(result.errors).toBeUndefined();
    expect(result.data).toEqual({ updateName: { id: '1', name: 'Jane Doe' } });
    expect(updateNameMock).toHaveBeenCalledExactlyOnceWith('1', 'Jane', 'Doe');
  });

  test('does not accept the id of another user', async () => {
    const result = await graphql({
      schema: guardedSchema,
      source: 'mutation { updateName(id: "2", firstName: "Jane", lastName: "Doe") { id } }',
      contextValue: { myId: '1' },
    });
    expect(result.errors?.[0].message).toContain('Unknown argument "id"');
    expect(updateNameMock).not.toHaveBeenCalled();
  });

  test('rejects signed-out users', async () => {
    const result = await graphql({
      schema: guardedSchema,
      source: 'mutation { updateName(firstName: "Jane", lastName: "Doe") { id } }',
      contextValue: { myId: null },
    });
    expect(result.errors?.[0].message).toBe('Not Authorised!');
    expect(updateNameMock).not.toHaveBeenCalled();
  });
});
