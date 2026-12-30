import { fileURLToPath } from 'node:url';
import hardhatNetworkHelpers from '@nomicfoundation/hardhat-network-helpers';
import hardhatNodeTestRunner from '@nomicfoundation/hardhat-node-test-runner';
import hardhatViem from '@nomicfoundation/hardhat-viem';
import hardhatViemAssertions from '@nomicfoundation/hardhat-viem-assertions';
import { defineConfig } from 'hardhat/config';
import solcPackage from 'solc/package.json' with { type: 'json' };

export default defineConfig({
  plugins: [hardhatNetworkHelpers, hardhatNodeTestRunner, hardhatViem, hardhatViemAssertions],
  solidity: {
    version: solcPackage.version,
    path: fileURLToPath(import.meta.resolve('solc/soljson.js')),
  },
  paths: {
    artifacts: 'build/artifacts',
    cache: 'build/cache',
  },
});
