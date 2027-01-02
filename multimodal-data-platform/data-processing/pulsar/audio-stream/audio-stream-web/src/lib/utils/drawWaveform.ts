export default function drawWaveform(canvas: HTMLCanvasElement, analyser: AnalyserNode): () => void {
  const { width, height } = canvas;
  const buffer = new Uint8Array(analyser.fftSize);
  const context = canvas.getContext('2d')!;
  const sliceWidth = width / buffer.length;
  let animationId = 0;

  function draw() {
    animationId = requestAnimationFrame(draw);
    analyser.getByteTimeDomainData(buffer);

    context.clearRect(0, 0, width, height);
    context.strokeStyle = '#00aa00';
    context.lineWidth = 1;
    context.beginPath();
    for (let i = 0; i < buffer.length; i++) {
      context.lineTo(i * sliceWidth, (buffer[i]! / 128) * (height / 2));
    }
    context.stroke();
  }
  draw();

  return () => cancelAnimationFrame(animationId);
}
