<script lang="ts">
  import type { DictationTranscript } from '$lib/types/dictation';

  type Props = {
    transcripts: DictationTranscript[];
    onCopy: (text: string) => void;
  };

  const { transcripts, onCopy }: Props = $props();
</script>

<ul>
  {#each transcripts as transcript (transcript)}
    <li>
      <p>{transcript.text}</p>
      {#if transcript.spokenText !== transcript.text}
        <p class="spoken">You said: {transcript.spokenText}</p>
      {/if}
      <footer>
        <span>
          {transcript.audioSeconds.toFixed(1)} s of speech, written in {transcript.transcribeSeconds.toFixed(1)} s
        </span>
        <button type="button" onclick={() => onCopy(transcript.text)}>Copy</button>
      </footer>
    </li>
  {/each}
</ul>

<style>
  ul {
    display: flex;
    flex-direction: column;
    gap: 8px;
    padding: 0;
    margin: 0;
    list-style: none;
  }

  li {
    padding: 12px;
    background-color: var(--surface);
    border: 1px solid var(--border);
    border-radius: 10px;
  }

  p {
    margin: 0 0 8px;
    line-height: 1.5;
    overflow-wrap: anywhere;
    user-select: text;
  }

  .spoken {
    font-size: 12px;
    color: var(--text-muted);
  }

  footer {
    display: flex;
    justify-content: space-between;
    font-size: 12px;
    color: var(--text-muted);
  }

  button {
    padding: 0;
    font: inherit;
    color: var(--text);
    text-decoration: underline;
    cursor: pointer;
    background: none;
    border: none;
  }
</style>
