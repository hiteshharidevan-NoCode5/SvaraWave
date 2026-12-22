import os, glob

# 1. Add AndroidX Media3 dependencies to android/app/build.gradle
gradle_path = "android/app/build.gradle"
with open(gradle_path, "r", encoding="utf-8") as f:
    gtxt = f.read()

media3_deps = """
    implementation 'androidx.media3:media3-exoplayer:1.11.1'
    implementation 'androidx.media3:media3-exoplayer-hls:1.11.1'
    implementation 'androidx.media3:media3-session:1.11.1'
"""
if "androidx.media3:media3-exoplayer" not in gtxt:
    gtxt = gtxt.replace("dependencies {", "dependencies {" + media3_deps, 1)
    with open(gradle_path, "w", encoding="utf-8") as f:
        f.write(gtxt)
    print("Added Media3 1.11.1 dependencies to build.gradle")

# 2. Register RADoiMediaService in AndroidManifest.xml
manifest_path = "android/app/src/main/AndroidManifest.xml"
with open(manifest_path, "r", encoding="utf-8") as f:
    mtxt = f.read()

service_xml = """
        <service
            android:name=".RADoiMediaService"
            android:foregroundServiceType="mediaPlayback"
            android:exported="true">
            <intent-filter>
                <action android:name="androidx.media3.session.MediaSessionService" />
            </intent-filter>
        </service>
"""
if ".RADoiMediaService" not in mtxt:
    mtxt = mtxt.replace("</application>", service_xml + "    </application>", 1)
    with open(manifest_path, "w", encoding="utf-8") as f:
        f.write(mtxt)
    print("Registered RADoiMediaService in AndroidManifest.xml")

# 3. Create RADoiMediaService.java
pkg_dir = "android/app/src/main/java/com/nocode5/svarawave"
os.makedirs(pkg_dir, exist_ok=True)
svc_path = os.path.join(pkg_dir, "RADoiMediaService.java")
svc_code = """package com.nocode5.svarawave;

import androidx.annotation.OptIn;
import androidx.media3.common.AudioAttributes;
import androidx.media3.common.C;
import androidx.media3.common.util.UnstableApi;
import androidx.media3.exoplayer.ExoPlayer;
import androidx.media3.session.MediaSession;
import android.media.audiofx.LoudnessEnhancer;
import androidx.media3.session.MediaSessionService;

public class RADoiMediaService extends MediaSessionService {
    private MediaSession mediaSession;
    private ExoPlayer player;
    private static LoudnessEnhancer loudnessEnhancer;
    private static boolean stableVolEnabled = true;
    public static void applyStableVolume(boolean enabled) {
        stableVolEnabled = enabled;
        try {
            if (loudnessEnhancer != null) {
                loudnessEnhancer.setTargetGain(enabled ? 600 : 0);
                loudnessEnhancer.setEnabled(enabled);
            }
        } catch (Exception ignored) {}
    }

    @OptIn(markerClass = UnstableApi.class)
    @Override
    public void onCreate() {
        super.onCreate();
        AudioAttributes attrs = new AudioAttributes.Builder()
            .setUsage(C.USAGE_MEDIA)
            .setContentType(C.AUDIO_CONTENT_TYPE_MUSIC)
            .build();
        player = new ExoPlayer.Builder(this)
            .setAudioAttributes(attrs, true)
            .setHandleAudioBecomingNoisy(true)
            .setWakeMode(C.WAKE_MODE_NETWORK)
            .build();
        mediaSession = new MediaSession.Builder(this, player).build();
        try {
            loudnessEnhancer = new LoudnessEnhancer(player.getAudioSessionId());
            applyStableVolume(stableVolEnabled);
        } catch (Exception ignored) {}
    }

    @Override
    public MediaSession onGetSession(MediaSession.ControllerInfo controllerInfo) {
        return mediaSession;
    }

    @Override
    public void onDestroy() {
        if (loudnessEnhancer != null) { try { loudnessEnhancer.release(); } catch (Exception ignored) {} loudnessEnhancer = null; }
        if (mediaSession != null) {
            mediaSession.release();
            mediaSession = null;
        }
        if (player != null) {
            player.release();
            player = null;
        }
        super.onDestroy();
    }
}
"""
with open(svc_path, "w", encoding="utf-8") as f:
    f.write(svc_code)
print("Created RADoiMediaService.java")

# 4. Rewire MainActivity.java with explicit HLS MimeType
main_files = glob.glob("android/app/src/main/java/**/MainActivity.java", recursive=True)
if main_files:
    mp = main_files[0]
    with open(mp, "r", encoding="utf-8") as f:
        main_txt = f.read()

    if "MediaController" not in main_txt:
        imports = """import android.content.ComponentName;
import androidx.core.content.ContextCompat;
import androidx.media3.common.MediaItem;
import androidx.media3.common.MimeTypes;
import androidx.media3.session.MediaController;
import androidx.media3.session.SessionToken;
import com.google.common.util.concurrent.ListenableFuture;
"""
        main_txt = main_txt.replace("import com.getcapacitor.BridgeActivity;", imports + "import com.getcapacitor.BridgeActivity;", 1)

        helper = """
    private MediaController radoiController;
    private String pendingStreamUrl = null;
    private boolean bindingController = false;

    private void ensureMediaController() {
        if (radoiController != null || bindingController) return;
        bindingController = true;
        SessionToken token = new SessionToken(this, new ComponentName(this, RADoiMediaService.class));
        ListenableFuture<MediaController> future = new MediaController.Builder(this, token).buildAsync();
        future.addListener(() -> {
            bindingController = false;
            try {
                radoiController = future.get();
                if (pendingStreamUrl != null) {
                    String u = pendingStreamUrl;
                    pendingStreamUrl = null;
                    playViaMedia3(u);
                }
            } catch (Exception ignored) {}
        }, ContextCompat.getMainExecutor(this));
    }

    private void playViaMedia3(String url) {
        if (url == null || url.isEmpty()) return;
        if (radoiController == null) {
            pendingStreamUrl = url;
            ensureMediaController();
            return;
        }
        MediaItem.Builder builder = new MediaItem.Builder().setUri(url);
        if (url.toLowerCase().contains(".m3u8")) {
            builder.setMimeType(MimeTypes.APPLICATION_M3U8);
        }
        radoiController.setMediaItem(builder.build());
        radoiController.prepare();
        radoiController.play();
    }

    private void stopViaMedia3() {
        pendingStreamUrl = null;
        if (radoiController != null) {
            radoiController.stop();
            radoiController.clearMediaItems();
        }
    }
"""
        main_txt = main_txt.replace("public class MainActivity extends BridgeActivity {", "public class MainActivity extends BridgeActivity {" + helper, 1)

        if "public void playUrl(String url)" in main_txt:
            main_txt = main_txt.replace(
                "@JavascriptInterface
        public void setStableVolume(boolean enabled) {
            runOnUiThread(() -> RADoiMediaService.applyStableVolume(enabled));
        }
        @JavascriptInterface
        public void playUrl(String url) {",
                "public void playUrl(String url) {\n            runOnUiThread(() -> playViaMedia3(url));\n            if (true) return;\n            // legacy:",
                1
            )
        if "private void stopNative()" in main_txt:
            main_txt = main_txt.replace(
                "private void stopNative() {",
                "private void stopNative() {\n        runOnUiThread(this::stopViaMedia3);\n        if (true) return;\n        // legacy:",
                1
            )

        with open(mp, "w", encoding="utf-8") as f:
            f.write(main_txt)
        print("Rewired MainActivity.java with explicit HLS MimeType")
