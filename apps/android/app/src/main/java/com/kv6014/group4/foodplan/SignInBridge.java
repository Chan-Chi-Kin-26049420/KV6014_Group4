package com.kv6014.group4.foodplan;

import android.app.Activity;
import android.content.ActivityNotFoundException;
import android.content.Intent;
import android.net.Uri;
import android.webkit.JavascriptInterface;
import android.webkit.WebView;

import org.json.JSONException;
import org.json.JSONObject;

/**
 * Signing in with GitHub, available to the page as window.FoodPlanSignIn
 * for a session.
 */
public class SignInBridge {

    public static final String NAME = "FoodPlanSignIn";
    public static final String RETURN_SCHEME = "foodplan";
    public static final String RETURN_HOST = "login";

    private final Activity activity;
    private final WebView webView;

    // A return that arrived before the page was ready to hear it
    private String pending;

    public SignInBridge(Activity activity, WebView webView) {

        this.activity = activity;
        this.webView = webView;

    }

    @JavascriptInterface
    public boolean isAvailable() {

        return true;

    }

    @JavascriptInterface
    public boolean open(String url) {

        Uri uri = Uri.parse(url);
        String scheme = uri.getScheme();

        if (!("https".equals(scheme) || "http".equals(scheme)) || !"/auth/github/start".equals(uri.getPath())) {
            return false;
        }

        try {
            activity.startActivity(new Intent(Intent.ACTION_VIEW, uri).addCategory(Intent.CATEGORY_BROWSABLE));
            return true;
        } catch (ActivityNotFoundException error) {
            return false;
        }

    }

    @JavascriptInterface
    public String takePending() {

        String result = pending;
        pending = null;
        return result;

    }

    public void receive(Uri uri) {

        if (uri == null || !RETURN_SCHEME.equals(uri.getScheme()) || !RETURN_HOST.equals(uri.getHost())) {
            return;
        }

        String result;

        try {
            result = new JSONObject()
                .put("code", uri.getQueryParameter("code") == null ? JSONObject.NULL : uri.getQueryParameter("code"))
                .put("error", uri.getQueryParameter("error") == null ? JSONObject.NULL : uri.getQueryParameter("error"))
                .toString();
        } catch (JSONException error) {
            return;
        }

        pending = result;
        String script = "window.dispatchEvent(new CustomEvent(\"foodplan-sign-in\", { detail: " + result + " }));";
        webView.post(() -> webView.evaluateJavascript(script, null));

    }

}
