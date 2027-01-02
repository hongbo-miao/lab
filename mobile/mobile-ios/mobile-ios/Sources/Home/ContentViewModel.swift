import CoreGraphics
import SwiftUI

@MainActor
@Observable
final class ContentViewModel {
  var isTranscribingAudio: Bool = false
  var transcribedText: String = ""
  var isGeneratingJoke: Bool = false
  var jokeText: String = ""
  var isStreamingAudioTranscription: Bool = false
  var streamingTranscribedText: String = ""
  var isPredictingBreastCancer: Bool = false
  var breastCancerPredictionText: String = ""
  var isRunningModernBertMaskedLanguageModel: Bool = false
  var modernBertPredictionDescription: String = ""
  var isGeneratingStableDiffusionImage: Bool = false
  var stableDiffusionImage: CGImage?

  @ObservationIgnored var realTimeAudioTranscriptionService: RealTimeAudioTranscriptionService?
}
