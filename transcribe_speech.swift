import Foundation
import Speech

guard CommandLine.arguments.count >= 3 else {
    fputs("Usage: swift transcribe_speech.swift input.wav output.json [locale]\n", stderr)
    exit(2)
}

let inputURL = URL(fileURLWithPath: CommandLine.arguments[1])
let outputURL = URL(fileURLWithPath: CommandLine.arguments[2])
let localeID = CommandLine.arguments.count >= 4 ? CommandLine.arguments[3] : "en_US"

guard let recognizer = SFSpeechRecognizer(locale: Locale(identifier: localeID)) else {
    fputs("Speech recognizer is unavailable for locale \(localeID)\n", stderr)
    exit(1)
}

let semaphore = DispatchSemaphore(value: 0)
var authorizationStatus: SFSpeechRecognizerAuthorizationStatus = .notDetermined

SFSpeechRecognizer.requestAuthorization { status in
    authorizationStatus = status
    semaphore.signal()
}
semaphore.wait()

guard authorizationStatus == .authorized else {
    fputs("Speech recognition authorization failed: \(authorizationStatus.rawValue)\n", stderr)
    exit(1)
}

let request = SFSpeechURLRecognitionRequest(url: inputURL)
request.shouldReportPartialResults = false
if #available(macOS 10.15, *) {
    request.addsPunctuation = true
}

let done = DispatchSemaphore(value: 0)
var finalResult: SFSpeechRecognitionResult?
var finalError: Error?

let task = recognizer.recognitionTask(with: request) { result, error in
    if let result = result {
        finalResult = result
        if result.isFinal {
            done.signal()
        }
    }
    if let error = error {
        finalError = error
        done.signal()
    }
}

let timeout = DispatchTime.now() + .seconds(60)
if done.wait(timeout: timeout) == .timedOut {
    task.cancel()
    fputs("Speech recognition timed out\n", stderr)
    exit(1)
}

if let error = finalError, finalResult == nil {
    fputs("Speech recognition failed: \(error.localizedDescription)\n", stderr)
    exit(1)
}

guard let result = finalResult else {
    fputs("No transcription result returned\n", stderr)
    exit(1)
}

let transcription = result.bestTranscription
let segments = transcription.segments.map { segment -> [String: Any] in
    [
        "word": segment.substring,
        "start": segment.timestamp,
        "end": segment.timestamp + segment.duration,
        "duration": segment.duration,
        "confidence": segment.confidence
    ]
}

let payload: [String: Any] = [
    "locale": localeID,
    "text": transcription.formattedString,
    "words": segments
]

let data = try JSONSerialization.data(withJSONObject: payload, options: [.prettyPrinted, .sortedKeys])
try data.write(to: outputURL)
print(transcription.formattedString)
