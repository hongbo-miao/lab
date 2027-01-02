import { finished } from 'node:stream/promises';
import { GraphQLNonNull, GraphQLObjectType, GraphQLString } from 'graphql';
import GraphQLUpload from 'graphql-upload/GraphQLUpload.mjs';
import formatUser from '../../dataSources/postgres/utils/formatUser.js';
import updateName from '../../dataSources/postgres/utils/updateName.js';
import getJWTToken from '../../security/utils/getJWTToken.js';
import FileGraphQLType from '../graphQLTypes/FileGraphQLType.js';
import SignInGraphQLType from '../graphQLTypes/SignInGraphQLType.js';
import UserGraphQLType from '../graphQLTypes/UserGraphQLType.js';

const mutation = new GraphQLObjectType({
  name: 'Mutation',
  fields: {
    signIn: {
      type: SignInGraphQLType,
      args: {
        email: { type: new GraphQLNonNull(GraphQLString) },
        password: { type: new GraphQLNonNull(GraphQLString) },
      },
      resolve: async (parentValue, args) => {
        const { email, password } = args;
        return {
          jwtToken: await getJWTToken(email, password),
        };
      },
    },
    updateName: {
      type: UserGraphQLType,
      args: {
        firstName: { type: new GraphQLNonNull(GraphQLString) },
        lastName: { type: new GraphQLNonNull(GraphQLString) },
      },
      resolve: async (parentValue, args, context) => {
        const { firstName, lastName } = args;
        const { myId } = context;
        return formatUser(await updateName(myId, firstName, lastName));
      },
    },
    uploadFile: {
      type: FileGraphQLType,
      args: {
        file: { type: new GraphQLNonNull(GraphQLUpload) },
      },
      resolve: async (parentValue, args) => {
        const { file } = args;
        const { filename, createReadStream } = await file;
        // Read the whole file, so that one over the size limit fails
        await finished(createReadStream().resume());
        return { name: filename };
      },
    },
  },
});

export default mutation;
