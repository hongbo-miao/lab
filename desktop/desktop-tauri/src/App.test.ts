import { clearMocks, mockIPC } from '@tauri-apps/api/mocks';
import { fireEvent, render, screen } from '@testing-library/svelte';
import { vi } from 'vitest';
import App from './App.svelte';

vi.mock('$lib/components/FieldChart.svelte', () => ({ default: () => {} }));

describe('App', () => {
  afterEach(clearMocks);

  test('show the opened flight log', async () => {
    mockIPC((command) => {
      expect(command).toBe('open_flight_log');
      return {
        fileName: 'flight.ulg',
        durationSeconds: 68.9,
        sampleCount: 5,
        isIncomplete: true,
        topics: [{ name: 'cpuload', sampleCount: 5, fieldNames: ['load'] }],
        skippedTopicNames: ['commander_state'],
      };
    });
    render(App);
    await fireEvent.click(screen.getByRole('button', { name: 'Open flight log' }));
    expect(await screen.findByText('flight.ulg')).toBeTruthy();
    expect(screen.getByText('The end of this log is missing or damaged')).toBeTruthy();
    expect(screen.getByText('Hidden, no usable timestamps: commander_state')).toBeTruthy();
  });

  test('show why a file cannot be opened', async () => {
    mockIPC(() => Promise.reject('Failed to read the flight log'));
    render(App);
    await fireEvent.click(screen.getByRole('button', { name: 'Open flight log' }));
    expect((await screen.findByRole('alert')).textContent).toBe('Failed to read the flight log');
  });
});
