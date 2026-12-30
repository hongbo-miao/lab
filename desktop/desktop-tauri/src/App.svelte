<script lang="ts">
  import FieldChart from '$lib/components/FieldChart.svelte';
  import TopicList from '$lib/components/TopicList.svelte';
  import type { Field, FlightLogSummary, TimeRange } from '$lib/types/flightLog';
  import getDefaultFields from '$lib/utils/getDefaultFields';
  import { invoke } from '@tauri-apps/api/core';

  let flightLog = $state.raw<FlightLogSummary>();
  let logNumber = $state(0);
  let selectedFields = $state.raw<Field[]>([]);
  let timeRange = $state.raw<TimeRange>({ start: 0, end: 0 });
  let isOpening = $state(false);
  let errorMessage = $state('');

  const isZoomed = $derived(
    flightLog !== undefined && (timeRange.start > 0 || timeRange.end < flightLog.durationSeconds),
  );

  const resetZoom = () => {
    timeRange = { start: 0, end: flightLog?.durationSeconds ?? 0 };
  };

  const openFlightLog = async () => {
    isOpening = true;
    errorMessage = '';
    try {
      const summary = await invoke<FlightLogSummary | null>('open_flight_log');
      if (summary) {
        flightLog = summary;
        logNumber += 1;
        selectedFields = getDefaultFields(summary.topics);
        resetZoom();
      }
    } catch (error) {
      errorMessage = String(error);
    } finally {
      isOpening = false;
    }
  };

  const toggleField = (field: Field) => {
    const otherFields = selectedFields.filter(
      ({ topicName, fieldName }) => topicName !== field.topicName || fieldName !== field.fieldName,
    );
    selectedFields = otherFields.length < selectedFields.length ? otherFields : [...selectedFields, field];
  };
</script>

<div class="app">
  <header class="toolbar">
    <button type="button" onclick={openFlightLog} disabled={isOpening}>
      {isOpening ? 'Opening…' : 'Open flight log'}
    </button>
    {#if flightLog}
      <strong>{flightLog.fileName}</strong>
      <span class="details">
        {flightLog.durationSeconds.toFixed(1)} s · {flightLog.sampleCount.toLocaleString()} samples
      </span>
      {#if flightLog.isIncomplete}
        <span class="error">The end of this log is missing or damaged</span>
      {/if}
      <button class="reset-zoom" type="button" onclick={resetZoom} disabled={!isZoomed}>Reset zoom</button>
    {/if}
  </header>
  {#if errorMessage}
    <p class="message error" role="alert">{errorMessage}</p>
  {/if}
  {#if flightLog}
    <div class="content">
      <aside>
        <TopicList topics={flightLog.topics} {selectedFields} onToggle={toggleField} />
        {#if flightLog.skippedTopicNames.length > 0}
          <p class="details">Hidden, no usable timestamps: {flightLog.skippedTopicNames.join(', ')}</p>
        {/if}
      </aside>
      <main>
        {#each selectedFields as field (`${logNumber}/${field.topicName}/${field.fieldName}`)}
          <FieldChart
            {field}
            {timeRange}
            onZoom={(range) => (timeRange = range)}
            onResetZoom={resetZoom}
            onRemove={() => toggleField(field)}
          />
        {:else}
          <p class="details">Select a field to plot it</p>
        {/each}
      </main>
    </div>
  {:else}
    <p class="message details">Open a PX4 flight log (.ulg) to plot it. Drag across a chart to zoom in.</p>
  {/if}
</div>

<style>
  .app {
    display: flex;
    flex-direction: column;
    height: 100vh;
  }

  .toolbar {
    display: flex;
    gap: 12px;
    align-items: center;
    padding: 12px;
    background-color: var(--surface);
    border-bottom: 1px solid var(--border);
  }

  .toolbar button {
    padding: 6px 12px;
    font: inherit;
    color: #fff;
    cursor: pointer;
    background-color: var(--accent);
    border: none;
    border-radius: 6px;
  }

  .toolbar button:disabled {
    cursor: default;
    opacity: 0.5;
  }

  .toolbar .reset-zoom {
    margin-left: auto;
  }

  .content {
    display: grid;
    flex: 1;
    grid-template-columns: 300px 1fr;
    min-height: 0;
  }

  aside {
    padding: 12px;
    overflow-y: auto;
    background-color: var(--surface);
    border-right: 1px solid var(--border);
  }

  main {
    display: flex;
    flex-direction: column;
    gap: 12px;
    min-width: 0;
    padding: 12px;
    overflow-y: auto;
  }

  .message {
    padding: 0 12px;
  }

  .details {
    color: var(--text-muted);
  }

  .error {
    color: var(--error);
  }
</style>
