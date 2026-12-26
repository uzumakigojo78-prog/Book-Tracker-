package com.mono.iconpack;

import android.app.Activity;
import android.app.AlertDialog;
import android.app.WallpaperManager;
import android.content.DialogInterface;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.content.pm.ResolveInfo;
import android.graphics.Color;
import android.graphics.Typeface;
import android.graphics.drawable.ColorDrawable;
import android.graphics.drawable.GradientDrawable;
import android.graphics.drawable.RippleDrawable;
import android.content.res.ColorStateList;
import android.os.Bundle;
import android.text.TextUtils;
import android.util.Log;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.view.WindowInsets;
import android.widget.GridLayout;
import android.widget.HorizontalScrollView;
import android.widget.ImageView;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;
import android.widget.Toast;

import java.util.ArrayList;
import java.util.Collections;
import java.util.List;

public class MainActivity extends Activity {
    private static final String NOVA = "com.teslacoilsw.launcher";
    private static final int GREY = 0xFFA6A6A6;
    private static final int[] WALLPAPERS = {R.drawable.wall_orbit, R.drawable.wall_contour,
            R.drawable.wall_halftone, R.drawable.wall_bend, R.drawable.wall_black};
    private static final int[] THUMBNAILS = {R.drawable.thumb_orbit, R.drawable.thumb_contour,
            R.drawable.thumb_halftone, R.drawable.thumb_bend, R.drawable.thumb_black};
    private static final String[] WALLPAPER_NAMES =
            {"Orbit", "Contour", "Halftone", "Bend", "Black"};

    private LinearLayout page;
    private TextView coverage;
    private TextView missing;
    private GridLayout grid;

    @Override
    protected void onCreate(Bundle state) {
        super.onCreate(state);
        final int side = dp(24);
        page = new LinearLayout(this);
        page.setOrientation(LinearLayout.VERTICAL);
        ScrollView scroll = new ScrollView(this);
        scroll.setClipToPadding(false);
        scroll.addView(page);
        scroll.setOnApplyWindowInsetsListener(new View.OnApplyWindowInsetsListener() {
            @Override
            public WindowInsets onApplyWindowInsets(View v, WindowInsets in) {
                v.setPadding(in.getSystemWindowInsetLeft(), in.getSystemWindowInsetTop(),
                        in.getSystemWindowInsetRight(), in.getSystemWindowInsetBottom());
                return in;
            }
        });

        TextView title = text(getString(R.string.app_name), 56, Color.WHITE);
        title.setTypeface(Typeface.create("sans-serif-thin", Typeface.NORMAL));
        add(title, side, 40);
        int count = getResources().getInteger(R.integer.icon_count);
        add(text(getString(R.string.tagline, count), 16, GREY), side, 0);
        coverage = text(getString(R.string.checking), 16, Color.WHITE);
        add(coverage, side, 16);

        if (isInstalled(NOVA)) add(applyButton(), side, 24);
        add(heading(R.string.steps_title), side, 40);
        add(text(getString(R.string.steps), 14, GREY), side, 8);

        add(heading(R.string.wallpapers), side, 40);
        add(text(getString(R.string.wallpaper_hint), 14, GREY), side, 4);
        add(wallpaperRow(side), 0, 16);

        add(heading(R.string.your_apps), side, 40);
        grid = new GridLayout(this);
        int width = getResources().getDisplayMetrics().widthPixels - 2 * side;
        grid.setColumnCount(Math.max(4, width / dp(88)));
        add(grid, side, 16);
        missing = text("", 14, GREY);
        missing.setVisibility(View.GONE);
        add(missing, side, 16);

        add(heading(R.string.credits_title), side, 40);
        add(text(getString(R.string.credits), 14, GREY), side, 8);
        add(new View(this), side, 40);

        setContentView(scroll);
        loadApps();
    }

    // ---- Your apps -------------------------------------------------------

    private static final class App implements Comparable<App> {
        String label;
        int icon;

        @Override
        public int compareTo(App other) {
            return label.compareToIgnoreCase(other.label);
        }
    }

    private void loadApps() {
        new Thread(new Runnable() {
            @Override
            public void run() {
                final List<App> apps = new ArrayList<>();
                try {
                    IconMap map = IconMap.load(MainActivity.this);
                    PackageManager pm = getPackageManager();
                    Intent launchable = new Intent(Intent.ACTION_MAIN)
                            .addCategory(Intent.CATEGORY_LAUNCHER);
                    for (ResolveInfo info : pm.queryIntentActivities(launchable, 0)) {
                        String pkg = info.activityInfo.packageName;
                        if (pkg.equals(getPackageName())) continue;
                        App app = new App();
                        app.label = String.valueOf(info.loadLabel(pm));
                        String name = map.find(pkg, info.activityInfo.name);
                        app.icon = name == null ? 0
                                : getResources().getIdentifier(name, "drawable", getPackageName());
                        apps.add(app);
                    }
                    Collections.sort(apps);
                } catch (Exception e) {
                    Log.e("Mono", "Could not read the app list", e);
                }
                runOnUiThread(new Runnable() {
                    @Override
                    public void run() {
                        if (!isDestroyed()) showApps(apps);
                    }
                });
            }
        }).start();
    }

    private void showApps(List<App> apps) {
        List<String> without = new ArrayList<>();
        int cell = (getResources().getDisplayMetrics().widthPixels - dp(48)) / grid.getColumnCount();
        for (App app : apps) {
            if (app.icon == 0) {
                without.add(app.label);
                continue;
            }
            LinearLayout box = new LinearLayout(this);
            box.setOrientation(LinearLayout.VERTICAL);
            box.setGravity(Gravity.CENTER_HORIZONTAL);
            ImageView icon = new ImageView(this);
            icon.setImageResource(app.icon);
            box.addView(icon, new LinearLayout.LayoutParams(dp(64), dp(64)));
            TextView label = text(app.label, 12, GREY);
            label.setGravity(Gravity.CENTER);
            label.setSingleLine(true);
            label.setEllipsize(TextUtils.TruncateAt.END);
            box.addView(label, new LinearLayout.LayoutParams(cell - dp(8),
                    ViewGroup.LayoutParams.WRAP_CONTENT));
            GridLayout.LayoutParams lp = new GridLayout.LayoutParams();
            lp.width = cell;
            lp.bottomMargin = dp(16);
            grid.addView(box, lp);
        }
        coverage.setText(getString(R.string.coverage, apps.size() - without.size(), apps.size()));
        if (!without.isEmpty()) {
            missing.setText(getString(R.string.missing, TextUtils.join(", ", without)));
            missing.setVisibility(View.VISIBLE);
        }
    }

    // ---- Applying --------------------------------------------------------

    private View applyButton() {
        TextView button = text(getString(R.string.apply), 16, Color.BLACK);
        button.setTypeface(Typeface.create("sans-serif-medium", Typeface.NORMAL));
        button.setGravity(Gravity.CENTER);
        button.setMinHeight(dp(52));
        GradientDrawable white = new GradientDrawable();
        white.setColor(Color.WHITE);
        white.setCornerRadius(dp(26));
        button.setBackground(new RippleDrawable(ColorStateList.valueOf(0x33000000), white, null));
        button.setOnClickListener(new View.OnClickListener() {
            @Override
            public void onClick(View v) {
                try {
                    startActivity(new Intent(NOVA + ".APPLY_ICON_THEME")
                            .setPackage(NOVA)
                            .putExtra(NOVA + ".extra.ICON_THEME_TYPE", "GO")
                            .putExtra(NOVA + ".extra.ICON_THEME_PACKAGE", getPackageName())
                            .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK));
                } catch (RuntimeException e) {
                    Log.w("Mono", "Nova refused the apply request", e);
                    toast(getString(R.string.apply_failed));
                }
            }
        });
        return button;
    }

    private boolean isInstalled(String pkg) {
        try {
            getPackageManager().getPackageInfo(pkg, 0);
            return true;
        } catch (PackageManager.NameNotFoundException e) {
            return false;
        }
    }

    // ---- Wallpapers ------------------------------------------------------

    private View wallpaperRow(int side) {
        LinearLayout row = new LinearLayout(this);
        row.setPadding(side, 0, side - dp(12), 0);
        for (int i = 0; i < WALLPAPERS.length; i++) {
            final int wallpaper = WALLPAPERS[i];
            LinearLayout item = new LinearLayout(this);
            item.setOrientation(LinearLayout.VERTICAL);
            ImageView thumb = new ImageView(this);
            thumb.setImageResource(THUMBNAILS[i]);
            thumb.setScaleType(ImageView.ScaleType.CENTER_CROP);
            GradientDrawable frame = new GradientDrawable();
            frame.setStroke(dp(1), 0xFF4D4D4D);
            thumb.setForeground(new RippleDrawable(
                    ColorStateList.valueOf(0x55FFFFFF), frame, new ColorDrawable(Color.WHITE)));
            thumb.setContentDescription(WALLPAPER_NAMES[i]);
            thumb.setOnClickListener(new View.OnClickListener() {
                @Override
                public void onClick(View v) {
                    chooseTarget(wallpaper);
                }
            });
            item.addView(thumb, new LinearLayout.LayoutParams(dp(117), dp(260)));
            TextView name = text(WALLPAPER_NAMES[i], 12, GREY);
            name.setPadding(0, dp(8), 0, 0);
            item.addView(name);
            LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(
                    ViewGroup.LayoutParams.WRAP_CONTENT, ViewGroup.LayoutParams.WRAP_CONTENT);
            lp.rightMargin = dp(12);
            row.addView(item, lp);
        }
        HorizontalScrollView scroller = new HorizontalScrollView(this);
        scroller.setHorizontalScrollBarEnabled(false);
        scroller.addView(row);
        return scroller;
    }

    private void chooseTarget(final int wallpaper) {
        final int[] targets = {WallpaperManager.FLAG_SYSTEM, WallpaperManager.FLAG_LOCK,
                WallpaperManager.FLAG_SYSTEM | WallpaperManager.FLAG_LOCK};
        new AlertDialog.Builder(this)
                .setItems(R.array.wallpaper_targets, new DialogInterface.OnClickListener() {
                    @Override
                    public void onClick(DialogInterface dialog, int which) {
                        setWallpaper(wallpaper, targets[which]);
                    }
                })
                .show();
    }

    private void setWallpaper(final int wallpaper, final int target) {
        new Thread(new Runnable() {
            @Override
            public void run() {
                String result;
                try {
                    WallpaperManager.getInstance(MainActivity.this).setResource(wallpaper, target);
                    result = getString(R.string.wallpaper_set);
                } catch (Exception e) {
                    Log.e("Mono", "Could not set wallpaper", e);
                    result = getString(R.string.wallpaper_failed, e.getMessage());
                }
                final String message = result;
                runOnUiThread(new Runnable() {
                    @Override
                    public void run() {
                        toast(message);
                    }
                });
            }
        }).start();
    }

    // ---- Small view helpers ----------------------------------------------

    private void add(View view, int side, int topDp) {
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        lp.setMargins(side, dp(topDp), side, 0);
        page.addView(view, lp);
    }

    private TextView heading(int string) {
        TextView view = text(getString(string), 20, Color.WHITE);
        view.setTypeface(Typeface.create("sans-serif-light", Typeface.NORMAL));
        return view;
    }

    private TextView text(String value, int sp, int color) {
        TextView view = new TextView(this);
        view.setText(value);
        view.setTextSize(sp);
        view.setTextColor(color);
        view.setLineSpacing(0, 1.15f);
        return view;
    }

    private void toast(String message) {
        Toast.makeText(this, message, Toast.LENGTH_LONG).show();
    }

    private int dp(int value) {
        return Math.round(value * getResources().getDisplayMetrics().density);
    }
}
