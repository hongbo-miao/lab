<script lang="ts">
  import './Copyright.css';

  type Props = {
    year: number;
  };

  const { year }: Props = $props();
</script>

<div class="hm-copyright">© {year} H.M.</div>
