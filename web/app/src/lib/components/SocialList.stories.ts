import SocialList from '$lib/components/SocialList.svelte';
import websites from '$lib/data/websites';
import type { Meta, StoryObj } from '@storybook/svelte-vite';

type Story = StoryObj<typeof SocialList>;

export const Primary: Story = {
  args: {
    websites,
  },
};

export const Empty: Story = {
  args: {
    websites: [],
  },
};

const meta: Meta<typeof SocialList> = {
  component: SocialList,
  title: 'SocialList',
};

export default meta;
