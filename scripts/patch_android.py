import glob

manifest = "android/app/src/main/AndroidManifest.xml"
with open(manifest, "r", encoding="utf-8") as f:
    mtxt = f.read()

if "android.permission.RECORD_AUDIO" not in mtxt:
    mtxt = mtxt.replace("<application", '    <uses-permission android:name="android.permission.RECORD_AUDIO" />\n    <application', 1)
    with open(manifest, "w", encoding="utf-8") as f:
        f.write(mtxt)

files = glob.glob("android/app/src/main/java/**/MainActivity.java", recursive=True)
if not files:
    raise SystemExit("MainActivity.java not found")

p = files[0]
with open(p, "r", encoding="utf-8") as f:
    txt = f.read()

if "RADoiVoiceSearch" not in txt:
    bridge_code = '''this.bridge.getWebView().addJavascriptInterface(new NativeAudioBridge(), "RADoiNativeAudio");
                  this.bridge.getWebView().addJavascriptInterface(new Object() {
                      @android.webkit.JavascriptInterface
                      public void startVoice(final String targetId) {
                          runOnUiThread(() -> {
                              try {
                                  android.content.Intent intent = new android.content.Intent(android.speech.RecognizerIntent.ACTION_RECOGNIZE_SPEECH);
                                  intent.putExtra(android.speech.RecognizerIntent.EXTRA_LANGUAGE_MODEL, android.speech.RecognizerIntent.LANGUAGE_MODEL_FREE_FORM);
                                  intent.putExtra(android.speech.RecognizerIntent.EXTRA_PROMPT, "Speak station name or song lyrics...");
                                  getIntent().putExtra("voice_target_id", targetId);
                                  startActivityForResult(intent, 7071);
                              } catch (Exception e) {
                                  if (bridge != null && bridge.getWebView() != null) {
                                      bridge.getWebView().evaluateJavascript("window.onNativeVoiceError && window.onNativeVoiceError('Voice service unavailable')", null);
                                  }
                              }
                          });
                      }
                  }, "RADoiVoiceSearch");'''
    txt = txt.replace('this.bridge.getWebView().addJavascriptInterface(new NativeAudioBridge(), "RADoiNativeAudio");', bridge_code, 1)

if "7071" not in txt:
    handler = """
    @Override
    protected void onActivityResult(int req, int res, android.content.Intent d) {
        super.onActivityResult(req, res, d);
        if (req == 7071 && res == android.app.Activity.RESULT_OK && d != null) {
            java.util.ArrayList<String> m = d.getStringArrayListExtra(android.speech.RecognizerIntent.EXTRA_RESULTS);
            if (m != null && !m.isEmpty() && this.bridge != null && this.bridge.getWebView() != null) {
                String s = m.get(0).replace("\\\\", "\\\\\\\\").replace("\\"", "\\\\\\"").replace("\\n", " ");
                String t = getIntent().getStringExtra("voice_target_id");
                if (t == null) t = "capsuleSearchInput";
                this.bridge.getWebView().evaluateJavascript("window.onNativeVoiceResult && window.onNativeVoiceResult(\\"" + t + "\\", \\"" + s + "\\")", null);
            }
        }
    }
}
"""
    idx = txt.rfind("}")
    txt = txt[:idx] + handler

with open(p, "w", encoding="utf-8") as f:
    f.write(txt)
print("scripts/patch_android.py verified!")
