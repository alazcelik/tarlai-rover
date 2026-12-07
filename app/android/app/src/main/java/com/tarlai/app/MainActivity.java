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

import java.io.ByteArrayInputStream;
import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.util.HashMap;
import java.util.Locale;
import java.util.Map;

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
                if (path == null || path.isEmpty() || path.equals("/")) path = "/index.html";
                String assetPath = path.startsWith("/") ? path.substring(1) : path;
                String mimeType = mime(path);
                try {
                    String rangeHeader = headerIgnoreCase(req.getRequestHeaders(), "Range");
                    ByteRange range = parseByteRange(rangeHeader);
                    if (range == null) {
                        InputStream in = getAssets().open(assetPath);
                        Map<String, String> headers = new HashMap<>();
                        headers.put("Accept-Ranges", "bytes");
                        return new WebResourceResponse(mimeType, encoding(mimeType), 200, "OK", headers, in);
                    }

                    byte[] bytes;
                    try (InputStream in = getAssets().open(assetPath)) {
                        bytes = readAll(in);
                    }
                    int totalLen = bytes.length;
                    if (totalLen == 0 || (range.suffix && range.end == 0) || (!range.suffix && range.start >= totalLen)) {
                        Map<String, String> headers = new HashMap<>();
                        headers.put("Accept-Ranges", "bytes");
                        headers.put("Content-Range", "bytes */" + totalLen);
                        return new WebResourceResponse("text/plain", "utf-8", 416, "Range Not Satisfiable",
                                headers, null);
                    }

                    int start;
                    int end;
                    if (range.suffix) {
                        start = (int) Math.max(0L, (long) totalLen - range.end);
                        end = totalLen - 1;
                    } else {
                        start = (int) range.start;
                        end = (range.end < 0 || range.end >= totalLen) ? (totalLen - 1) : (int) range.end;
                    }
                    int len = end - start + 1;

                    Map<String, String> headers = new HashMap<>();
                    headers.put("Accept-Ranges", "bytes");
                    headers.put("Content-Range", "bytes " + start + "-" + end + "/" + totalLen);
                    headers.put("Content-Length", String.valueOf(len));
                    return new WebResourceResponse(mimeType, null, 206, "Partial Content", headers,
                            new ByteArrayInputStream(bytes, start, len));
                } catch (IOException e) {
                    return new WebResourceResponse("text/plain", "utf-8", 404, "Not found",
                            null, null);
                }
            }
        });
        setBars("#14231A", false);
        if (saved != null) web.restoreState(saved); else web.loadUrl(START);
    }

    static String headerIgnoreCase(Map<String, String> headers, String name) {
        if (headers == null) return null;
        String direct = headers.get(name);
        if (direct != null) return direct;
        for (Map.Entry<String, String> e : headers.entrySet()) {
            if (e.getKey() != null && e.getKey().equalsIgnoreCase(name)) {
                return e.getValue();
            }
        }
        return null;
    }

    static ByteRange parseByteRange(String header) {
        if (header == null) return null;
        String trimmed = header.trim();
        if (!trimmed.toLowerCase(Locale.ROOT).startsWith("bytes=")) return null;
        String spec = trimmed.substring(6).trim();
        if (spec.isEmpty() || spec.indexOf(',') >= 0) return null;
        int dash = spec.indexOf('-');
        if (dash < 0 || spec.indexOf('-', dash + 1) >= 0) return null;
        String startPart = spec.substring(0, dash).trim();
        String endPart = spec.substring(dash + 1).trim();
        if (startPart.isEmpty() && endPart.isEmpty()) return null;

        if (startPart.isEmpty()) {
            long suffixLen = parseNonNegLong(endPart);
            if (suffixLen < 0) return null;
            return new ByteRange(true, 0, suffixLen);
        }

        long start = parseNonNegLong(startPart);
        if (start < 0) return null;
        if (endPart.isEmpty()) return new ByteRange(false, start, -1);
        long end = parseNonNegLong(endPart);
        if (end < 0 || end < start) return null;
        return new ByteRange(false, start, end);
    }

    static long parseNonNegLong(String s) {
        if (s.isEmpty()) return -1;
        long val = 0;
        for (int i = 0; i < s.length(); i++) {
            char c = s.charAt(i);
            if (c < '0' || c > '9') return -1;
            int d = c - '0';
            if (val > (Long.MAX_VALUE - d) / 10) return Long.MAX_VALUE;
            val = val * 10 + d;
        }
        return val;
    }

    static byte[] readAll(InputStream in) throws IOException {
        ByteArrayOutputStream out = new ByteArrayOutputStream();
        byte[] buf = new byte[16384];
        int n;
        while ((n = in.read(buf)) != -1) {
            out.write(buf, 0, n);
        }
        return out.toByteArray();
    }

    static final class ByteRange {
        final boolean suffix;
        final long start;
        final long end;

        ByteRange(boolean suffix, long start, long end) {
            this.suffix = suffix;
            this.start = start;
            this.end = end;
        }
    }

    static String encoding(String mimeType) {
        if (mimeType.startsWith("text/")
                || "application/javascript".equals(mimeType)
                || "application/json".equals(mimeType)
                || "image/svg+xml".equals(mimeType)) {
            return "utf-8";
        }
        return null;
    }

    static String mime(String p) {
        if (p == null) return "application/octet-stream";
        String low = p.toLowerCase(Locale.ROOT);
        if (low.endsWith(".html")) return "text/html";
        if (low.endsWith(".js")) return "application/javascript";
        if (low.endsWith(".css")) return "text/css";
        if (low.endsWith(".svg")) return "image/svg+xml";
        if (low.endsWith(".png")) return "image/png";
        if (low.endsWith(".jpg") || low.endsWith(".jpeg")) return "image/jpeg";
        if (low.endsWith(".webp")) return "image/webp";
        if (low.endsWith(".woff2")) return "font/woff2";
        if (low.endsWith(".json")) return "application/json";
        if (low.endsWith(".wasm")) return "application/wasm";
        if (low.endsWith(".onnx")) return "application/octet-stream";
        if (low.endsWith(".mp4")) return "video/mp4";
        if (low.endsWith(".webm")) return "video/webm";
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
