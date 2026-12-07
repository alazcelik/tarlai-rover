package com.tarlai.app;

import android.app.Activity;
import android.content.Intent;
import android.content.pm.ActivityInfo;
import android.graphics.Color;
import android.os.Build;
import android.os.Bundle;
import android.os.VibrationEffect;
import android.os.Vibrator;
import android.provider.Settings;
import android.view.View;
import android.view.WindowManager;
import android.webkit.JavascriptInterface;
import android.webkit.WebResourceRequest;
import android.webkit.WebResourceResponse;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;

import java.io.IOException;
import java.io.InputStream;

/**
 * The whole app is one WebView showing the screens in assets/ (copied from app/web).
 *
 * Why a fake web address (http://app.tarlai.invalid/) instead of file:///android_asset/?
 * Pages loaded from file:// are not allowed to read their own images back from a canvas,
 * and the leaf health check needs exactly that. Serving the same files under a normal
 * http address fixes it, and saved settings (localStorage) work as usual.
 * ".invalid" is a name that can never exist on the internet, so nothing leaves the phone.
 */
public class MainActivity extends Activity {
    static final String HOST = "app.tarlai.invalid";
    static final String START = "http://" + HOST + "/index.html";

    WebView web;

    @Override
    protected void onCreate(Bundle saved) {
        super.onCreate(saved);
        web = new WebView(this);
        setContentView(web);

        WebSettings s = web.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);           // localStorage: settings and missions are saved here
        s.setMediaPlaybackRequiresUserGesture(false);
        s.setTextZoom(100);                     // the layout is designed at 100 %, ignore the phone's font zoom

        web.addJavascriptInterface(new Bridge(), "Android");
        web.setWebViewClient(new WebViewClient() {
            @Override
            public WebResourceResponse shouldInterceptRequest(WebView view, WebResourceRequest req) {
                if (!HOST.equals(req.getUrl().getHost())) return null;   // the rover etc.: normal network
                String path = req.getUrl().getPath();
                if (path == null || path.equals("/")) path = "/index.html";
                try {
                    InputStream in = getAssets().open(path.substring(1));
                    return new WebResourceResponse(mime(path), "utf-8", in);
                } catch (IOException e) {
                    return new WebResourceResponse("text/plain", "utf-8", 404, "Not found",
                            null, null);
                }
            }
        });
        setBars("#14231A", false);
        if (saved != null) web.restoreState(saved); else web.loadUrl(START);
    }

    static String mime(String p) {
        if (p.endsWith(".html")) return "text/html";
        if (p.endsWith(".js")) return "application/javascript";
        if (p.endsWith(".css")) return "text/css";
        if (p.endsWith(".svg")) return "image/svg+xml";
        if (p.endsWith(".png")) return "image/png";
        if (p.endsWith(".jpg") || p.endsWith(".jpeg")) return "image/jpeg";
        if (p.endsWith(".woff2")) return "font/woff2";
        if (p.endsWith(".json")) return "application/json";
        return "application/octet-stream";
    }

    @Override
    protected void onSaveInstanceState(Bundle out) {
        super.onSaveInstanceState(out);
        web.saveState(out);
    }

    // Android back button: let the page close a sheet or go back a screen first.
    @Override
    public void onBackPressed() {
        web.evaluateJavascript("window.tarlaiBack ? window.tarlaiBack() : false", value -> {
            if (!"true".equals(value)) MainActivity.super.onBackPressed();
        });
    }

    void setBars(String color, boolean darkIcons) {
        int c = Color.parseColor(color);
        getWindow().setStatusBarColor(c);
        getWindow().setNavigationBarColor(c);
        int flags = 0;
        if (darkIcons) {
            flags |= View.SYSTEM_UI_FLAG_LIGHT_STATUS_BAR;
            flags |= View.SYSTEM_UI_FLAG_LIGHT_NAVIGATION_BAR;
        }
        getWindow().getDecorView().setSystemUiVisibility(flags);
    }

    /** Small helpers the page can call as window.Android.xxx(). */
    class Bridge {
        @JavascriptInterface public boolean isApp() { return true; }

        // Monitor screen is landscape, everything else portrait.
        @JavascriptInterface public void landscape(boolean on) {
            runOnUiThread(() -> {
                setRequestedOrientation(on ? ActivityInfo.SCREEN_ORIENTATION_SENSOR_LANDSCAPE
                                           : ActivityInfo.SCREEN_ORIENTATION_PORTRAIT);
                // Full screen while watching the camera, like a drone app.
                View d = getWindow().getDecorView();
                if (on) d.setSystemUiVisibility(View.SYSTEM_UI_FLAG_FULLSCREEN
                        | View.SYSTEM_UI_FLAG_HIDE_NAVIGATION | View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY);
            });
        }

        @JavascriptInterface public void bars(String color, boolean darkIcons) {
            runOnUiThread(() -> setBars(color, darkIcons));
        }

        // Keep the screen awake while a mission is being watched.
        @JavascriptInterface public void keepAwake(boolean on) {
            runOnUiThread(() -> {
                if (on) getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
                else getWindow().clearFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
            });
        }

        @JavascriptInterface public void vibrate(int ms) {
            Vibrator v = (Vibrator) getSystemService(VIBRATOR_SERVICE);
            if (v == null) return;
            v.vibrate(VibrationEffect.createOneShot(ms, VibrationEffect.DEFAULT_AMPLITUDE));
        }

        @JavascriptInterface public void openWifiSettings() {
            startActivity(new Intent(Settings.ACTION_WIFI_SETTINGS));
        }

        @JavascriptInterface public void share(String text) {
            Intent i = new Intent(Intent.ACTION_SEND);
            i.setType("text/plain");
            i.putExtra(Intent.EXTRA_TEXT, text);
            startActivity(Intent.createChooser(i, null));
        }
    }
}
