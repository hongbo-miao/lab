<script lang="ts">
  import 'uplot/dist/uPlot.min.css';
  import type { Field, Series, TimeRange } from '$lib/types/flightLog';
  import { invoke } from '@tauri-apps/api/core';
  import { MediaQuery } from 'svelte/reactivity';
  import uPlot from 'uplot';

  type Props = {
    field: Field;
    timeRange: TimeRange;
    onZoom: (timeRange: TimeRange) => void;
    onResetZoom: () => void;
    onRemove: () => void;
  };

  const { field, timeRange, onZoom, onResetZoom, onRemove }: Props = $props();

  const CHART_HEIGHT = 180;
  const LIGHT_COLORS = { text: '#666666', grid: '#e7e7e7', line: '#257de0' };
  const DARK_COLORS = { text: '#9c9c9c', grid: '#303030', line: '#338ced' };
  const isDark = new MediaQuery('(prefers-color-scheme: dark)');
  const colors = $derived(isDark.current ? DARK_COLORS : LIGHT_COLORS);
  const title = $derived(`${field.topicName}.${field.fieldName}`);

  let container: HTMLDivElement;
  let width = $state(0);
  let errorMessage = $state('');
  let chart: uPlot | undefined;

  const createChart = () =>
    new uPlot(
      {
        width,
        height: CHART_HEIGHT,
        scales: { x: { time: false, range: () => [timeRange.start, timeRange.end] } },
        axes: [
          { stroke: () => colors.text, grid: { stroke: () => colors.grid, width: 1 } },
          {
            stroke: () => colors.text,
            grid: { stroke: () => colors.grid, width: 1 },
            size: 80,
            values: (_, splits) => splits.map((split) => split.toLocaleString('en-US', { maximumFractionDigits: 6 })),
          },
        ],
        series: [
          { label: 'Time (s)', value: (_, value) => value?.toFixed(3) ?? '--' },
          {
            label: 'Value',
            stroke: () => colors.line,
            width: 2,
            points: { show: false },
            value: (_, value) => value?.toPrecision(6) ?? '--',
          },
        ],
        cursor: {
          drag: { setScale: false, x: true, y: false },
          sync: { key: 'flight-log' },
          bind: {
            dblclick: () => () => {
              onResetZoom();
              return null;
            },
          },
        },
        hooks: {
          setSelect: [
            (self) => {
              const { left, width: selectedWidth } = self.select;
              if (selectedWidth > 0) {
                onZoom({ start: self.posToVal(left, 'x'), end: self.posToVal(left + selectedWidth, 'x') });
              }
            },
          ],
        },
      },
      [[], []],
      container,
    );

  $effect(() => {
    if (width === 0) return;
    let isStale = false;
    invoke<Series>('get_series', { ...field, ...timeRange, bucketCount: width })
      .then(({ times, values }) => {
        if (isStale) return;
        chart ??= createChart();
        chart.setSize({ width, height: CHART_HEIGHT });
        chart.setSelect({ left: 0, top: 0, width: 0, height: 0 }, false);
        chart.setData([times, values]);
        errorMessage = '';
      })
      .catch((error: unknown) => {
        if (!isStale) errorMessage = String(error);
      });
    return () => {
      isStale = true;
    };
  });

  $effect(() => {
    if (colors) chart?.redraw();
  });

  $effect(() => () => chart?.destroy());
</script>

<section class="chart" aria-label={title}>
  <header>
    <h2>{title}</h2>
    <button type="button" onclick={onRemove} aria-label={`Remove ${title}`}>×</button>
  </header>
  {#if errorMessage}
    <p role="alert">{errorMessage}</p>
  {/if}
  <div bind:this={container} bind:clientWidth={width}></div>
</section>

<style>
  .chart {
    padding: 12px;
    background-color: var(--surface);
    border: 1px solid var(--border);
    border-radius: 8px;
  }

  header {
    display: flex;
    justify-content: space-between;
  }

  h2 {
    margin: 0;
    font-size: 14px;
    font-weight: 600;
  }

  button {
    font-size: 18px;
    line-height: 1;
    color: var(--text-muted);
    cursor: pointer;
    background: none;
    border: none;
  }

  [role='alert'] {
    color: var(--error);
  }
</style>
