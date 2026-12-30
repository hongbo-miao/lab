<script lang="ts">
  import type { Field, Topic } from '$lib/types/flightLog';

  type Props = {
    topics: Topic[];
    selectedFields: Field[];
    onToggle: (field: Field) => void;
  };

  const { topics, selectedFields, onToggle }: Props = $props();

  const { compare } = new Intl.Collator('en-US', { numeric: true });

  let query = $state('');

  const visibleTopics = $derived.by(() => {
    const words = query.toLowerCase().split(/\s+/);
    return topics
      .map((topic) => ({
        ...topic,
        fieldNames: topic.fieldNames.toSorted(compare).filter((fieldName) => {
          const name = `${topic.name}.${fieldName}`.toLowerCase();
          return words.every((word) => name.includes(word));
        }),
      }))
      .filter((topic) => topic.fieldNames.length > 0);
  });

  const isSelected = (topicName: string, fieldName: string) =>
    selectedFields.some((field) => field.topicName === topicName && field.fieldName === fieldName);
</script>

<input class="search" type="search" placeholder="Search fields" aria-label="Search fields" bind:value={query} />
{#each visibleTopics as topic (topic.name)}
  <details open={query !== '' || selectedFields.some((field) => field.topicName === topic.name)}>
    <summary>
      {topic.name}
      <span class="sample-count">{topic.sampleCount.toLocaleString()}</span>
    </summary>
    {#each topic.fieldNames as fieldName (fieldName)}
      <label class="field">
        <input
          type="checkbox"
          checked={isSelected(topic.name, fieldName)}
          onchange={() => onToggle({ topicName: topic.name, fieldName })}
        />
        {fieldName}
      </label>
    {/each}
  </details>
{:else}
  <p class="empty">No matching fields</p>
{/each}

<style>
  .search {
    width: 100%;
    padding: 8px;
    margin-bottom: 8px;
    font: inherit;
    color: inherit;
    background-color: var(--background);
    border: 1px solid var(--border);
    border-radius: 6px;
  }

  summary {
    padding: 4px 0;
    overflow-wrap: anywhere;
    cursor: pointer;
  }

  .sample-count,
  .empty {
    color: var(--text-muted);
  }

  .field {
    display: flex;
    gap: 6px;
    align-items: center;
    padding: 2px 0 2px 16px;
    overflow-wrap: anywhere;
    cursor: pointer;
  }
</style>
