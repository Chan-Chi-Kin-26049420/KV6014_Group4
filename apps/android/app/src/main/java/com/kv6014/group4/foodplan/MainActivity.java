package com.kv6014.group4.foodplan;

import android.content.ActivityNotFoundException;
import android.content.ClipData;
import android.content.Intent;
import android.content.pm.ApplicationInfo;
import android.net.Uri;
import android.os.Bundle;
import android.provider.MediaStore;
import android.webkit.ValueCallback;
import android.webkit.WebChromeClient;
import android.webkit.WebSettings;
import android.webkit.WebResourceRequest;
import android.webkit.WebResourceResponse;
import android.webkit.WebView;
import android.webkit.WebViewClient;

import androidx.activity.EdgeToEdge;
import androidx.activity.OnBackPressedCallback;
import androidx.activity.result.ActivityResultLauncher;
import androidx.activity.result.contract.ActivityResultContracts;
import androidx.appcompat.app.AppCompatActivity;
import androidx.core.content.FileProvider;
import androidx.core.graphics.Insets;
import androidx.core.view.ViewCompat;
import androidx.core.view.WindowInsetsCompat;
import androidx.webkit.WebViewAssetLoader;

import java.io.File;
import java.io.IOException;

public class MainActivity extends AppCompatActivity {

    private WebView webView;
    private SpeechBridge speechBridge;
    private TextBridge textBridge;
    private SignInBridge signInBridge;

    private ValueCallback<Uri[]> photoCallback;
    private File cameraPhoto;
    private Uri cameraPhotoUri;

    private final ActivityResultLauncher<Intent> photoPicker = registerForActivityResult(
        new ActivityResultContracts.StartActivityForResult(),
        result -> {

            Uri[] photos = null;

            if (result.getResultCode() == RESULT_OK) {

                Intent data = result.getData();

                if (data != null && data.getData() != null) {
                    photos = new Uri[] { data.getData() };
                } else if (cameraPhoto != null && cameraPhoto.length() > 0) {
                    photos = new Uri[] { cameraPhotoUri };
                }

            }

            if (photoCallback != null) {
                photoCallback.onReceiveValue(photos);
                photoCallback = null;
            }

        }
    );

    @Override
    protected void onCreate(Bundle savedInstanceState) {

        super.onCreate(savedInstanceState);
        EdgeToEdge.enable(this);
        setContentView(R.layout.activity_main);

        webView = findViewById(R.id.webview);

        WebSettings settings = webView.getSettings();
        settings.setJavaScriptEnabled(true);
        settings.setDomStorageEnabled(true);
        settings.setAllowFileAccess(false);
        settings.setAllowContentAccess(false);

        // Allow the packaged HTTPS page to request HTTP backends during development.
        if ((getApplicationInfo().flags & ApplicationInfo.FLAG_DEBUGGABLE) != 0) {
            settings.setMixedContentMode(WebSettings.MIXED_CONTENT_ALWAYS_ALLOW);
        } else {
            settings.setMixedContentMode(WebSettings.MIXED_CONTENT_NEVER_ALLOW);
        }

        // Serve packaged files from a stable HTTPS origin so JavaScript modules can load.
        WebViewAssetLoader assetLoader = new WebViewAssetLoader.Builder()
            .addPathHandler("/assets/", new WebViewAssetLoader.AssetsPathHandler(this))
            .build();

        webView.setWebViewClient(new WebViewClient() {

            @Override
            public WebResourceResponse shouldInterceptRequest(WebView view, WebResourceRequest request) {
                return assetLoader.shouldInterceptRequest(request.getUrl());
            }
            
        });

        // Speech-to-text and receipt reading for AI Helper
        speechBridge = new SpeechBridge(this, webView);
        webView.addJavascriptInterface(speechBridge, SpeechBridge.NAME);
        textBridge = new TextBridge(webView);
        webView.addJavascriptInterface(textBridge, TextBridge.NAME);

        // GitHub sign-in opens the browser and comes back through foodplan://login
        signInBridge = new SignInBridge(this, webView);
        webView.addJavascriptInterface(signInBridge, SignInBridge.NAME);
        signInBridge.receive(getIntent().getData());

        webView.setWebChromeClient(new WebChromeClient() {

            @Override
            public boolean onShowFileChooser(WebView view, ValueCallback<Uri[]> callback, FileChooserParams params) {
                return choosePhoto(callback, params);
            }

        });

        webView.loadUrl("https://appassets.androidplatform.net/assets/www/index.html");

        ViewCompat.setOnApplyWindowInsetsListener(findViewById(R.id.main), (view, windowInsets) -> {

            // Keep the WebView clear of system bars and display cutouts once, at the native boundary.
            int nativeInsetTypes = WindowInsetsCompat.Type.systemBars()
                | WindowInsetsCompat.Type.displayCutout();
            Insets nativeInsets = windowInsets.getInsets(nativeInsetTypes);
            view.setPadding(nativeInsets.left, nativeInsets.top, nativeInsets.right, nativeInsets.bottom);

            // Forward keyboard insets and subsequent updates to the WebView normally.
            return new WindowInsetsCompat.Builder(windowInsets)
                .setInsets(nativeInsetTypes, Insets.NONE)
                .build();

        });

        getOnBackPressedDispatcher().addCallback(this, new OnBackPressedCallback(true) {
            @Override
            public void handleOnBackPressed() {
                if (webView.canGoBack()) {
                    webView.goBack();
                } else {
                    setEnabled(false);
                    getOnBackPressedDispatcher().onBackPressed();
                }
            }
        });

    }

    // The browser sends GitHub sign-in back here while the app is already open
    @Override
    protected void onNewIntent(Intent intent) {

        super.onNewIntent(intent);
        setIntent(intent);
        signInBridge.receive(intent.getData());

    }

    @Override
    protected void onPause() {

        super.onPause();
        speechBridge.cancel();

    }

    @Override
    protected void onDestroy() {

        speechBridge.destroy();
        textBridge.close();
        deleteCameraPhotos();
        super.onDestroy();

    }

    private boolean choosePhoto(ValueCallback<Uri[]> callback, WebChromeClient.FileChooserParams params) {

        if (photoCallback != null) {
            photoCallback.onReceiveValue(null);
        }

        photoCallback = callback;
        deleteCameraPhotos();

        Intent chooser = Intent.createChooser(params.createIntent(), "Choose a receipt photo");

        try {

            File folder = new File(getCacheDir(), "photos");

            if (folder.isDirectory() || folder.mkdirs()) {

                // An empty file for the camera to write the photo
                cameraPhoto = File.createTempFile("receipt", ".jpg", folder);
                cameraPhotoUri = FileProvider.getUriForFile(this, getPackageName() + ".files", cameraPhoto);

                Intent camera = new Intent(MediaStore.ACTION_IMAGE_CAPTURE);
                camera.putExtra(MediaStore.EXTRA_OUTPUT, cameraPhotoUri);
                camera.setClipData(ClipData.newRawUri("", cameraPhotoUri));
                camera.addFlags(Intent.FLAG_GRANT_WRITE_URI_PERMISSION | Intent.FLAG_GRANT_READ_URI_PERMISSION);
                
                chooser.putExtra(Intent.EXTRA_INITIAL_INTENTS, new Intent[] { camera });

            }

            photoPicker.launch(chooser);

        } catch (ActivityNotFoundException | IllegalArgumentException | IOException error) {

            photoCallback = null;
            return false;

        }

        return true;

    }

    // Photos are only needed while the page reads them
    private void deleteCameraPhotos() {

        File[] photos = new File(getCacheDir(), "photos").listFiles();

        if (photos != null) {
            for (File photo : photos) {
                photo.delete();
            }
        }

        cameraPhoto = null;
        cameraPhotoUri = null;

    }

}
