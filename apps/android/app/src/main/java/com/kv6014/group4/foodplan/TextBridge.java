package com.kv6014.group4.foodplan;

import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.graphics.Rect;
import android.util.Base64;
import android.webkit.JavascriptInterface;
import android.webkit.WebView;

import com.google.mlkit.vision.common.InputImage;
import com.google.mlkit.vision.text.Text;
import com.google.mlkit.vision.text.TextRecognition;
import com.google.mlkit.vision.text.TextRecognizer;
import com.google.mlkit.vision.text.latin.TextRecognizerOptions;

import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;

/**
 * Text recognition for receipt photos, available to the page as window.FoodPlanText.
 * ML Kit reads the photo on the phone with a model packaged in the app
 */
public class TextBridge {

    public static final String NAME = "FoodPlanText";

    private final WebView webView;
    private final TextRecognizer recognizer = TextRecognition.getClient(TextRecognizerOptions.DEFAULT_OPTIONS);

    public TextBridge(WebView webView) {

        this.webView = webView;

    }

    @JavascriptInterface
    public boolean isAvailable() {

        return true;

    }

    @JavascriptInterface
    public void read(int request, String photo) {

        Bitmap bitmap;

        try {
            byte[] bytes = Base64.decode(photo.substring(photo.indexOf(',') + 1), Base64.DEFAULT);
            bitmap = BitmapFactory.decodeByteArray(bytes, 0, bytes.length);
        } catch (IllegalArgumentException error) {
            bitmap = null;
        }

        if (bitmap == null) {
            send(request, "error", JSONObject.quote("This photo could not be opened. Try another one."));
            return;
        }

        recognizer.process(InputImage.fromBitmap(bitmap, 0))
            .addOnSuccessListener(text -> send(request, "result", lines(text).toString()))
            .addOnFailureListener(error -> send(request, "error", JSONObject.quote("The receipt could not be read. Try again in good light.")));

    }

    public void close() {

        recognizer.close();

    }

    private static JSONArray lines(Text text) {

        JSONArray lines = new JSONArray();

        for (Text.TextBlock block : text.getTextBlocks()) {

            for (Text.Line line : block.getLines()) {

                Rect box = line.getBoundingBox();

                if (box == null) {
                    continue;
                }

                try {
                    lines.put(new JSONObject()
                        .put("text", line.getText())
                        .put("left", box.left)
                        .put("top", box.top)
                        .put("right", box.right)
                        .put("bottom", box.bottom));
                } catch (JSONException error) {
                    // A line that cannot be written is left out
                }

            }

        }

        return lines;

    }

    private void send(int request, String type, String value) {

        String script = "window.dispatchEvent(new CustomEvent(\"foodplan-text\", { detail: { request: "
            + request + ", type: " + JSONObject.quote(type) + ", value: " + value + " } }));";

        webView.post(() -> webView.evaluateJavascript(script, null));

    }

}
