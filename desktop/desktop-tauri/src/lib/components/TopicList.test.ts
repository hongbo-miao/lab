import TopicList from '$lib/components/TopicList.svelte';
import type { Field } from '$lib/types/flightLog';
import { fireEvent, render, screen } from '@testing-library/svelte';
import { vi } from 'vitest';

const topics = [
  { name: 'battery_status', sampleCount: 10, fieldNames: ['current_a', 'voltage_v'] },
  { name: 'cpuload', sampleCount: 5, fieldNames: ['load'] },
];

describe('TopicList', () => {
  test('search by topic and field name', async () => {
    render(TopicList, { topics, selectedFields: [], onToggle: vi.fn<(field: Field) => void>() });
    await fireEvent.input(screen.getByRole('searchbox'), { target: { value: 'battery volt' } });
    expect(screen.getAllByRole('checkbox')).toHaveLength(1);
    expect(screen.getByLabelText('voltage_v')).toBeTruthy();
  });

  test('toggle a field', async () => {
    const onToggle = vi.fn<(field: Field) => void>();
    render(TopicList, { topics, selectedFields: [{ topicName: 'cpuload', fieldName: 'load' }], onToggle });
    const checkbox = screen.getByLabelText<HTMLInputElement>('load');
    expect(checkbox.checked).toBe(true);
    await fireEvent.click(checkbox);
    expect(onToggle).toHaveBeenCalledExactlyOnceWith({ topicName: 'cpuload', fieldName: 'load' });
  });
});
