package com.kv6014.group4.foodplan;

import android.Manifest;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.os.Bundle;
import android.speech.RecognitionListener;
import android.speech.RecognizerIntent;
import android.speech.SpeechRecognizer;
import android.webkit.JavascriptInterface;
import android.webkit.WebView;

import androidx.activity.result.ActivityResultLauncher;
import androidx.activity.result.contract.ActivityResultContracts;
import androidx.appcompat.app.AppCompatActivity;
import androidx.core.content.ContextCompat;

import org.json.JSONObject;

import java.util.ArrayList;
import java.util.Locale;

/**
 * Speech-to-text for AI Helper, available to the page as window.FoodPlanSpeech
 */
public class SpeechBridge {

    public static final String NAME = "FoodPlanSpeech";

    // Keep listening through pauses while the button is held; some phones may stop sooner
    private static final long HOLD_SILENCE_MILLIS = 10000L;

    private final AppCompatActivity activity;
    private final WebView webView;
    private final ActivityResultLauncher<String> microphonePermission;
    private SpeechRecognizer recognizer;

    public SpeechBridge(AppCompatActivity activity, WebView webView) {

        this.activity = activity;
        this.webView = webView;
        this.microphonePermission = activity.registerForActivityResult(
            new ActivityResultContracts.RequestPermission(),
            granted -> {
                if (granted) {
                    startListening();
                } else {
                    send("error", "Allow microphone access for FoodPlan in Settings to talk to AI Helper.");
                }
            }
        );

    }

    @JavascriptInterface
    public boolean isAvailable() {

        return SpeechRecognizer.isRecognitionAvailable(activity);

    }

    @JavascriptInterface
    public void start() {

        activity.runOnUiThread(() -> {
            if (ContextCompat.checkSelfPermission(activity, Manifest.permission.RECORD_AUDIO) == PackageManager.PERMISSION_GRANTED) {
                startListening();
            } else {
                microphonePermission.launch(Manifest.permission.RECORD_AUDIO);
            }
        });

    }

    @JavascriptInterface
    public void stop() {

        activity.runOnUiThread(() -> {
            if (recognizer != null) {
                recognizer.stopListening();
            }
        });

    }

    public void cancel() {

        if (recognizer != null) {
            recognizer.cancel();
            send("end", "");
        }

    }

    public void destroy() {

        if (recognizer != null) {
            recognizer.destroy();
            recognizer = null;
        }

    }

    private void startListening() {

        if (recognizer == null) {
            recognizer = SpeechRecognizer.createSpeechRecognizer(activity);
            recognizer.setRecognitionListener(new Listener());
        }

        Intent intent = new Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH);
        intent.putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL, RecognizerIntent.LANGUAGE_MODEL_FREE_FORM);
        intent.putExtra(RecognizerIntent.EXTRA_LANGUAGE, Locale.getDefault().toLanguageTag());
        intent.putExtra(RecognizerIntent.EXTRA_PARTIAL_RESULTS, true);
        intent.putExtra(RecognizerIntent.EXTRA_SPEECH_INPUT_COMPLETE_SILENCE_LENGTH_MILLIS, HOLD_SILENCE_MILLIS);
        intent.putExtra(RecognizerIntent.EXTRA_SPEECH_INPUT_POSSIBLY_COMPLETE_SILENCE_LENGTH_MILLIS, HOLD_SILENCE_MILLIS);

        recognizer.startListening(intent);

    }

    private void send(String type, String text) {

        String script = "window.dispatchEvent(new CustomEvent(\"foodplan-speech\", { detail: { type: "
            + JSONObject.quote(type) + ", text: " + JSONObject.quote(text) + " } }));";

        webView.post(() -> webView.evaluateJavascript(script, null));

    }

    private static String firstResult(Bundle results) {

        ArrayList<String> texts = results == null ? null : results.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION);

        return texts == null || texts.isEmpty() ? "" : texts.get(0);

    }

    private static String errorMessage(int error) {

        switch (error) {
            case SpeechRecognizer.ERROR_NO_MATCH:
            case SpeechRecognizer.ERROR_SPEECH_TIMEOUT:
                return "I didn't catch that. Hold the microphone and try again.";
            case SpeechRecognizer.ERROR_INSUFFICIENT_PERMISSIONS:
                return "Allow microphone access for FoodPlan in Settings to talk to AI Helper.";
            case SpeechRecognizer.ERROR_NETWORK:
            case SpeechRecognizer.ERROR_NETWORK_TIMEOUT:
                return "Speech recognition needs an internet connection on this phone. You can type instead.";
            case SpeechRecognizer.ERROR_RECOGNIZER_BUSY:
                return "The microphone is busy. Try again in a moment.";
            default:
                return "Speech could not be recognised. Try again or type instead.";
        }

    }

    private class Listener implements RecognitionListener {

        @Override
        public void onReadyForSpeech(Bundle params) {
            send("listening", "");
        }

        @Override
        public void onPartialResults(Bundle partialResults) {
            send("partial", firstResult(partialResults));
        }

        @Override
        public void onResults(Bundle results) {
            send("result", firstResult(results));
        }

        @Override
        public void onError(int error) {
            send("error", errorMessage(error));
        }

        @Override
        public void onBeginningOfSpeech() {
        }

        @Override
        public void onRmsChanged(float rmsdB) {
        }

        @Override
        public void onBufferReceived(byte[] buffer) {
        }

        @Override
        public void onEndOfSpeech() {
        }

        @Override
        public void onEvent(int eventType, Bundle params) {
        }

    }

}
