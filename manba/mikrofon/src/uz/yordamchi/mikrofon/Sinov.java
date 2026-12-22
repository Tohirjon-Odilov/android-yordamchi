package uz.yordamchi.mikrofon;

import android.Manifest;
import android.app.Activity;
import android.content.pm.PackageManager;
import android.media.AudioFormat;
import android.media.AudioRecord;
import android.media.MediaRecorder;
import android.os.Build;
import android.os.Bundle;
import android.util.Log;
import android.view.Gravity;
import android.view.WindowManager;
import android.widget.TextView;

import org.json.JSONObject;

import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.FileOutputStream;
import java.nio.ByteBuffer;
import java.nio.ByteOrder;

/** Har bir yozish rejimini 3 soniyadan sinab, natijani logcat'ga JSON qilib chiqaradi. */
public class Sinov extends Activity {
    private static final int RATE = 16000;
    private static final Object[][] MODES = {
            {"oddiy", "Diktofon rejimi", MediaRecorder.AudioSource.MIC},
            {"qongiroq", "Qo'ng'iroq rejimi", MediaRecorder.AudioSource.VOICE_COMMUNICATION},
            {"video", "Video rejimi", MediaRecorder.AudioSource.CAMCORDER},
            {"nutq", "Ovozli qidiruv rejimi", MediaRecorder.AudioSource.VOICE_RECOGNITION}};
    private TextView view;
    private boolean started;

    @Override protected void onCreate(Bundle state) {
        super.onCreate(state);
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        view = new TextView(this);
        view.setGravity(Gravity.CENTER);
        view.setTextSize(26);
        view.setPadding(48, 48, 48, 48);
        setContentView(view);
    }

    @Override protected void onResume() {
        super.onResume();
        if (Build.VERSION.SDK_INT >= 23
                && checkSelfPermission(Manifest.permission.RECORD_AUDIO) != PackageManager.PERMISSION_GRANTED) {
            if (!started) view.setText("Mikrofonga ruxsat bering");
            requestPermissions(new String[]{Manifest.permission.RECORD_AUDIO}, 1);
        } else if (!started) {
            started = true;
            new Thread(this::run).start();
        }
    }

    private void show(final String s) { runOnUiThread(() -> view.setText(s)); }

    private void run() {
        String id = getIntent().getStringExtra("run");
        for (Object[] m : MODES) {
            show("Baland ovozda gapiring\n\n" + m[1]);
            JSONObject r = new JSONObject();
            try {
                r.put("key", m[0]).put("name", m[1]);
                try {
                    record((String) m[0], (Integer) m[2], r);
                } catch (Exception e) {
                    r.put("error", "Yozib bo'lmadi: " + e.getMessage());
                }
            } catch (org.json.JSONException ignored) { }
            Log.i("YORDAMCHI_MIC", id + " " + r);
        }
        Log.i("YORDAMCHI_MIC", id + " TAMOM");
        show("Sinov tugadi.\nNatija kompyuterda.");
    }

    private void record(String key, int source, JSONObject out) throws Exception {
        int min = AudioRecord.getMinBufferSize(RATE, AudioFormat.CHANNEL_IN_MONO, AudioFormat.ENCODING_PCM_16BIT);
        AudioRecord rec = new AudioRecord(source, RATE, AudioFormat.CHANNEL_IN_MONO,
                AudioFormat.ENCODING_PCM_16BIT, Math.max(min, RATE));
        if (rec.getState() != AudioRecord.STATE_INITIALIZED) {
            rec.release();
            throw new IllegalStateException("audio tizimi ochilmadi");
        }
        ByteArrayOutputStream pcm = new ByteArrayOutputStream();
        int peak = 0;
        long skip = RATE * 3 / 10, total = 0, end = System.currentTimeMillis() + 6000;
        try {
            rec.startRecording();
            short[] buf = new short[1600];
            while (total < RATE * 3L && System.currentTimeMillis() < end) {
                int n = rec.read(buf, 0, buf.length);
                if (n < 0) throw new IllegalStateException("o'qish xatosi " + n);
                ByteBuffer bytes = ByteBuffer.allocate(n * 2).order(ByteOrder.LITTLE_ENDIAN);
                for (int i = 0; i < n; i++) {
                    bytes.putShort(buf[i]);
                    if (total + i > skip) peak = Math.max(peak, Math.abs((int) buf[i])); // boshidagi chertki hisobga olinmaydi
                }
                pcm.write(bytes.array());
                total += n;
            }
            rec.stop();
        } finally {
            rec.release();
        }
        if (total == 0) throw new IllegalStateException("ma'lumot kelmadi");
        out.put("zero", peak == 0);
        out.put("peak", peak == 0 ? -96 : Math.round(20 * Math.log10(peak / 32768.0)));

        byte[] data = pcm.toByteArray();
        ByteBuffer h = ByteBuffer.allocate(44).order(ByteOrder.LITTLE_ENDIAN);
        h.put("RIFF".getBytes()).putInt(36 + data.length).put("WAVEfmt ".getBytes()).putInt(16)
                .putShort((short) 1).putShort((short) 1).putInt(RATE).putInt(RATE * 2)
                .putShort((short) 2).putShort((short) 16).put("data".getBytes()).putInt(data.length);
        try (FileOutputStream f = new FileOutputStream(new File(getExternalFilesDir(null), key + ".wav"))) {
            f.write(h.array());
            f.write(data);
        }
    }
}
