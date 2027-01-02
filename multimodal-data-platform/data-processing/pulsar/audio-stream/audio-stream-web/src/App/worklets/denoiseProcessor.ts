import { type DenoiseState, Rnnoise } from '@shiguredo/rnnoise-wasm';

declare class AudioWorkletProcessor {
  readonly port: MessagePort;
}
declare function registerProcessor(
  name: string,
  processor: new (options: AudioWorkletNodeOptions) => AudioWorkletProcessor,
): void;

const PCM_16_BIT_SCALE = 32768;

// RNNoise only starts when it finds a window or a worker, and a worklet has neither
Object.assign(globalThis, { WorkerGlobalScope: globalThis.constructor });

let rnnoise: Rnnoise | null = null;
Rnnoise.load()
  .then((instance) => {
    rnnoise = instance;
  })
  .catch((error: unknown) => console.error('Failed to load RNNoise:', error));

class DenoiseProcessor extends AudioWorkletProcessor {
  private readonly denoiseStrength: number;
  private denoiseState: DenoiseState | null = null;
  private inputFrame = new Float32Array();
  private outputFrame = new Float32Array();
  private frameOffset = 0;
  private isStopped = false;

  constructor(options: AudioWorkletNodeOptions) {
    super();
    this.denoiseStrength = options.processorOptions.denoiseStrength;
    this.port.onmessage = (event: MessageEvent<'stop'>) => {
      if (event.data !== 'stop') return;
      this.isStopped = true;
      this.denoiseState?.destroy();
      this.denoiseState = null;
    };
  }

  process(inputs: Float32Array[][], outputs: Float32Array[][]): boolean {
    if (this.isStopped) return false;
    const input = inputs[0]?.[0];
    const output = outputs[0]?.[0];
    if (!input || !output) return true;

    if (!rnnoise) {
      output.set(input);
      return true;
    }
    if (!this.denoiseState) {
      this.denoiseState = rnnoise.createDenoiseState();
      this.inputFrame = new Float32Array(rnnoise.frameSize);
      this.outputFrame = new Float32Array(rnnoise.frameSize);
    }

    for (let i = 0; i < input.length; i++) {
      output[i] = this.outputFrame[this.frameOffset]! / PCM_16_BIT_SCALE;
      this.inputFrame[this.frameOffset] = input[i]! * PCM_16_BIT_SCALE;
      this.frameOffset++;
      if (this.frameOffset === this.inputFrame.length) {
        this.denoiseFrame(this.denoiseState);
        this.frameOffset = 0;
      }
    }
    return true;
  }

  private denoiseFrame(denoiseState: DenoiseState) {
    this.outputFrame.set(this.inputFrame);
    denoiseState.processFrame(this.outputFrame);
    for (let i = 0; i < this.outputFrame.length; i++) {
      this.outputFrame[i] =
        this.inputFrame[i]! * (1 - this.denoiseStrength) + this.outputFrame[i]! * this.denoiseStrength;
    }
  }
}

registerProcessor('denoise', DenoiseProcessor);
