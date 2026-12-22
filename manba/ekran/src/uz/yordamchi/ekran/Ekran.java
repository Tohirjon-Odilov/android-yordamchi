package uz.yordamchi.ekran;

import android.app.Activity;
import android.app.AlertDialog;
import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.content.IntentFilter;
import android.content.SharedPreferences;
import android.content.pm.ApplicationInfo;
import android.content.pm.PackageManager;
import android.content.pm.ResolveInfo;
import android.graphics.Bitmap;
import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.Typeface;
import android.graphics.drawable.Drawable;
import android.graphics.drawable.GradientDrawable;
import android.net.Uri;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.provider.Settings;
import android.text.TextUtils;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.widget.ImageView;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;
import android.widget.Toast;

import java.text.Collator;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.Calendar;
import java.util.Collections;
import java.util.HashSet;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

/** Yengil bosh ekran: internet, xizmat va kutubxonalarsiz, faqat ilovalar va soat. */
public class Ekran extends Activity {
    private static final int BG = 0xFF0E1A1C, INK = 0xFFF1EDE4, SOFT = 0xFF93A5A4, ACCENT = 0xFFFFB066;
    private static final String[] OYLAR = {"yanvar", "fevral", "mart", "aprel", "may", "iyun", "iyul",
            "avgust", "sentabr", "oktabr", "noyabr", "dekabr"};
    private static final String[] KUNLAR = {"Yakshanba", "Dushanba", "Seshanba", "Chorshanba", "Payshanba",
            "Juma", "Shanba"};

    private static class App {
        String pkg, name;
        Intent intent;
        Bitmap icon;
        int color;
        boolean system;
    }

    private final Handler ui = new Handler(Looper.getMainLooper());
    private final ExecutorService worker = Executors.newSingleThreadExecutor();
    private final List<App> apps = new ArrayList<>();
    private SharedPreferences prefs;
    private LinearLayout body;
    private ScrollView scroll;
    private TextView clock, date;

    private final Runnable tick = new Runnable() {
        @Override public void run() {
            Calendar c = Calendar.getInstance();
            clock.setText(String.format("%02d:%02d", c.get(Calendar.HOUR_OF_DAY), c.get(Calendar.MINUTE)));
            date.setText(KUNLAR[c.get(Calendar.DAY_OF_WEEK) - 1] + ", " + c.get(Calendar.DAY_OF_MONTH) + "-"
                    + OYLAR[c.get(Calendar.MONTH)]);
            ui.postDelayed(this, 60000 - System.currentTimeMillis() % 60000 + 50);
        }
    };
    private final BroadcastReceiver changed = new BroadcastReceiver() {
        @Override public void onReceive(Context context, Intent intent) { load(); }
    };

    @Override protected void onCreate(Bundle state) {
        super.onCreate(state);
        prefs = getSharedPreferences("ekran", MODE_PRIVATE);
        scroll = new ScrollView(this);
        scroll.setBackgroundColor(BG);
        scroll.setVerticalScrollBarEnabled(false);
        scroll.setClipToPadding(false);
        scroll.setFitsSystemWindows(true);
        body = new LinearLayout(this);
        body.setOrientation(LinearLayout.VERTICAL);
        body.setClipChildren(false);
        body.setClipToPadding(false);
        scroll.addView(body);
        setContentView(scroll);
        clock = text(52, INK, Typeface.create("sans-serif-light", Typeface.NORMAL));
        date = text(17, SOFT, Typeface.DEFAULT);

        IntentFilter filter = new IntentFilter(Intent.ACTION_PACKAGE_ADDED);
        filter.addAction(Intent.ACTION_PACKAGE_REMOVED);
        filter.addAction(Intent.ACTION_PACKAGE_CHANGED);
        filter.addDataScheme("package");
        registerReceiver(changed, filter);
        load();
    }

    @Override protected void onResume() { super.onResume(); ui.removeCallbacks(tick); tick.run(); }
    @Override protected void onPause() { ui.removeCallbacks(tick); super.onPause(); }
    @Override protected void onDestroy() { unregisterReceiver(changed); worker.shutdownNow(); super.onDestroy(); }
    @Override public void onBackPressed() { scroll.smoothScrollTo(0, 0); }
    @Override protected void onNewIntent(Intent intent) { super.onNewIntent(intent); scroll.smoothScrollTo(0, 0); }

    @Override public void onConfigurationChanged(android.content.res.Configuration c) {
        super.onConfigurationChanged(c);
        draw(null);
    }

    private void load() {
        if (worker.isShutdown()) return;
        worker.execute(new Runnable() {
            @Override public void run() {
                final List<App> found = query();
                ui.post(new Runnable() {
                    @Override public void run() { apps.clear(); apps.addAll(found); draw(null); }
                });
            }
        });
    }

    private List<App> query() {
        PackageManager pm = getPackageManager();
        Map<String, App> map = new LinkedHashMap<>();
        for (String category : new String[]{"android.intent.category.LEANBACK_LAUNCHER", Intent.CATEGORY_LAUNCHER}) {
            Intent main = new Intent(Intent.ACTION_MAIN).addCategory(category);
            for (ResolveInfo r : pm.queryIntentActivities(main, 0)) {
                String pkg = r.activityInfo.packageName;
                if (map.containsKey(pkg) || pkg.equals(getPackageName())) continue;
                try {
                    App a = new App();
                    a.pkg = pkg;
                    a.name = r.loadLabel(pm).toString();
                    a.intent = new Intent(main).setClassName(pkg, r.activityInfo.name)
                            .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_RESET_TASK_IF_NEEDED);
                    a.system = (r.activityInfo.applicationInfo.flags & ApplicationInfo.FLAG_SYSTEM) != 0;
                    a.icon = bitmap(r.loadIcon(pm));
                    a.color = tint(a.icon);
                    map.put(pkg, a);
                } catch (RuntimeException ignored) {
                    // buzilgan ilova butun ekranni to'xtatmasin
                }
            }
        }
        List<App> list = new ArrayList<>(map.values());
        final Collator order = Collator.getInstance();
        Collections.sort(list, (x, y) -> order.compare(x.name, y.name));
        return list;
    }

    private Bitmap bitmap(Drawable d) {
        int s = dp(56);
        Bitmap b = Bitmap.createBitmap(s, s, Bitmap.Config.ARGB_8888);
        d.setBounds(0, 0, s, s);
        d.draw(new Canvas(b));
        return b;
    }

    /** Belgining eng ko'zga tashlanadigan rangidan to'q fon rangi. */
    private static int tint(Bitmap b) {
        float x = 0, y = 0, weight = 0;
        float[] hsv = new float[3];
        for (int i = 2; i < b.getWidth(); i += 5) for (int j = 2; j < b.getHeight(); j += 5) {
            int p = b.getPixel(i, j);
            if (Color.alpha(p) < 128) continue;
            Color.colorToHSV(p, hsv);
            float w = hsv[1] * hsv[2];
            x += w * Math.cos(Math.toRadians(hsv[0]));
            y += w * Math.sin(Math.toRadians(hsv[0]));
            weight += w;
        }
        if (weight < 4) return 0xFF223133;
        float hue = (float) ((Math.toDegrees(Math.atan2(y, x)) + 360) % 360);
        return Color.HSVToColor(new float[]{hue, 0.52f, 0.33f});
    }

    private List<String> pinned() {
        String s = prefs.getString("tepa", "");
        return s.isEmpty() ? new ArrayList<String>() : new ArrayList<>(Arrays.asList(s.split(",")));
    }

    private void draw(String focusPkg) {
        int width = getResources().getConfiguration().screenWidthDp;
        int side = width >= 700 ? 48 : 20;
        int columns = Math.max(2, (width - side * 2) / 150);
        body.removeAllViews();
        body.setPadding(dp(side), dp(28), dp(side), dp(40));

        LinearLayout head = new LinearLayout(this);
        head.setGravity(Gravity.CENTER_VERTICAL);
        head.setPadding(dp(6), 0, dp(6), 0);
        head.setClipChildren(false);
        head.setClipToPadding(false);
        LinearLayout time = new LinearLayout(this);
        time.setOrientation(LinearLayout.VERTICAL);
        detach(clock);
        detach(date);
        time.addView(clock);
        time.addView(date);
        head.addView(time, new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1));
        head.addView(action("Wi-Fi", Settings.ACTION_WIFI_SETTINGS));
        head.addView(action("Sozlamalar", Settings.ACTION_SETTINGS));
        body.addView(head);

        List<App> top = new ArrayList<>();
        for (String pkg : pinned()) for (App a : apps) if (a.pkg.equals(pkg)) top.add(a);
        HashSet<App> used = new HashSet<>(top);
        List<App> rest = new ArrayList<>();
        for (App a : apps) if (!used.contains(a)) rest.add(a);

        View first = null;
        if (!top.isEmpty()) first = section("Sevimlilar", top, columns, focusPkg);
        View all = section(top.isEmpty() ? "Ilovalar. Tepaga qo'yish uchun OK tugmasini bosib turing" : "Barcha ilovalar",
                rest, columns, focusPkg);
        final View target = first != null ? first : all;
        if (focusPkg == null && target != null) target.post(new Runnable() {
            @Override public void run() { target.requestFocus(); scroll.scrollTo(0, 0); }
        });
    }

    private View section(String title, List<App> list, int columns, String focusPkg) {
        TextView label = text(15, SOFT, Typeface.DEFAULT);
        label.setText(title);
        label.setPadding(dp(6), dp(26), 0, dp(8));
        body.addView(label);
        View first = null;
        LinearLayout row = null;
        for (int i = 0; i < list.size(); i++) {
            if (i % columns == 0) {
                row = new LinearLayout(this);
                row.setClipChildren(false);
                row.setWeightSum(columns);
                body.addView(row, new LinearLayout.LayoutParams(-1, -2));
            }
            final View tile = tile(list.get(i));
            LinearLayout.LayoutParams p = new LinearLayout.LayoutParams(0, dp(112), 1);
            p.setMargins(dp(6), dp(6), dp(6), dp(6));
            row.addView(tile, p);
            if (first == null) first = tile;
            if (list.get(i).pkg.equals(focusPkg)) tile.post(new Runnable() {
                @Override public void run() { tile.requestFocus(); }
            });
        }
        return first;
    }

    private View tile(final App a) {
        LinearLayout box = new LinearLayout(this);
        box.setOrientation(LinearLayout.VERTICAL);
        box.setGravity(Gravity.CENTER);
        box.setPadding(dp(8), dp(8), dp(8), dp(8));
        ImageView icon = new ImageView(this);
        icon.setImageBitmap(a.icon);
        box.addView(icon, new LinearLayout.LayoutParams(dp(52), dp(52)));
        TextView name = text(14, INK, Typeface.DEFAULT);
        name.setText(a.name);
        name.setSingleLine();
        name.setEllipsize(TextUtils.TruncateAt.END);
        name.setPadding(0, dp(8), 0, 0);
        name.setGravity(Gravity.CENTER_HORIZONTAL);
        box.addView(name);
        box.setContentDescription(a.name);
        focusable(box, a.color);
        box.setOnClickListener(new View.OnClickListener() {
            @Override public void onClick(View v) { open(a.intent); }
        });
        box.setOnLongClickListener(new View.OnLongClickListener() {
            @Override public boolean onLongClick(View v) { menu(a); return true; }
        });
        return box;
    }

    private View action(String label, final String action) {
        TextView v = text(16, INK, Typeface.DEFAULT);
        v.setText(label);
        v.setPadding(dp(18), dp(12), dp(18), dp(12));
        focusable(v, 0xFF1B2C2E);
        LinearLayout.LayoutParams p = new LinearLayout.LayoutParams(-2, -2);
        p.leftMargin = dp(10);
        v.setLayoutParams(p);
        v.setOnClickListener(new View.OnClickListener() {
            @Override public void onClick(View x) { open(new Intent(action)); }
        });
        return v;
    }

    private void focusable(View v, int color) {
        final GradientDrawable bg = new GradientDrawable();
        bg.setColor(color);
        bg.setCornerRadius(dp(12));
        v.setBackground(bg);
        v.setFocusable(true);
        v.setClickable(true);
        v.setOnFocusChangeListener(new View.OnFocusChangeListener() {
            @Override public void onFocusChange(View x, boolean on) {
                bg.setStroke(on ? dp(3) : 0, ACCENT);
                x.animate().scaleX(on ? 1.07f : 1f).scaleY(on ? 1.07f : 1f).setDuration(110);
            }
        });
    }

    private void menu(final App a) {
        final List<String> list = pinned();
        final boolean on = list.contains(a.pkg);
        List<String> items = new ArrayList<>(Arrays.asList(on ? "Sevimlilardan olish" : "Sevimlilarga qo'shish",
                "Ilova sozlamalari"));
        if (!a.system) items.add("O'chirib tashlash");
        new AlertDialog.Builder(this).setTitle(a.name).setItems(items.toArray(new String[0]), (d, which) -> {
            if (which == 0) {
                if (on) list.remove(a.pkg); else list.add(a.pkg);
                prefs.edit().putString("tepa", TextUtils.join(",", list)).apply();
                draw(a.pkg);
            } else {
                open(new Intent(which == 1 ? Settings.ACTION_APPLICATION_DETAILS_SETTINGS : Intent.ACTION_DELETE,
                        Uri.parse("package:" + a.pkg)));
            }
        }).show();
    }

    private void open(Intent i) {
        try {
            startActivity(i);
        } catch (RuntimeException e) {
            Toast.makeText(this, "Bu qurilmada ochib bo'lmadi", Toast.LENGTH_SHORT).show();
        }
    }

    private static void detach(View v) {
        if (v.getParent() != null) ((ViewGroup) v.getParent()).removeView(v);
    }

    private TextView text(int sp, int color, Typeface face) {
        TextView t = new TextView(this);
        t.setTextSize(sp);
        t.setTextColor(color);
        t.setTypeface(face);
        return t;
    }

    private int dp(float v) { return Math.round(v * getResources().getDisplayMetrics().density); }
}
