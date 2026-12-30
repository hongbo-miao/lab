import Copyright from '$lib/components/Copyright.svelte';
import type { Meta, StoryObj } from '@storybook/svelte-vite';

type Story = StoryObj<typeof Copyright>;

export const Primary: Story = {
  args: {
    year: 1990,
  },
};

const meta: Meta<typeof Copyright> = {
  component: Copyright,
  title: 'Copyright',
};

export default meta;
