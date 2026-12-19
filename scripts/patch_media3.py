import os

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
import androidx.media3.session.MediaSessionService;

public class RADoiMediaService extends MediaSessionService {
    private MediaSession mediaSession;
    private ExoPlayer player;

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
    }

    @Override
    public MediaSession onGetSession(MediaSession.ControllerInfo controllerInfo) {
        return mediaSession;
    }

    @Override
    public void onDestroy() {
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
