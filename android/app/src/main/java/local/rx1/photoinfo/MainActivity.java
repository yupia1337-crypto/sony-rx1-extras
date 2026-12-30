package local.rx1.photoinfo;

import android.app.Activity;
import android.app.PendingIntent;
import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.content.IntentFilter;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.hardware.usb.UsbManager;
import android.hardware.usb.UsbDevice;
import android.os.Build;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.os.SystemClock;
import android.view.Gravity;
import android.view.View;
import android.view.WindowManager;
import android.widget.Button;
import android.widget.ImageView;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;

import static local.rx1.photoinfo.Survey.*;
import local.rx1.photoinfo.CameraReader.Seen;

public final class MainActivity extends Activity {
    private static final int INK = 0xfff1f4f5, MUTED = 0xffbdc6ca, ACCENT = 0xffffaf6d, OK = 0xff91e2c2;
    private static final String PERMISSION = "local.rx1.photoinfo.PERMISSION";
    private static final String EXTRA_ID = "observation";
    private final Handler main = new Handler(Looper.getMainLooper());
    private CameraReader reader;
    private Seen seen;
    private boolean resumed, registered, received;
    private boolean readOnce;
    private boolean attachLaunch, previous;
    private int reads;
    private PendingIntent request;
    private Run active;
    private Result result;

    private TextView title, message, link, grant, model, caps;
    private Button start;
    private LinearLayout report;

    private static final class Run implements CameraReader.Active {
        final long id = SystemClock.elapsedRealtimeNanos();
        final Seen target;
        volatile boolean valid = true;
        Run(Seen seen) { target = seen; }
        public boolean valid() { return valid; }
    }

    private final Runnable poll = new Runnable() {
        @Override public void run() {
            if (!resumed) return;
            update();
            main.postDelayed(this, 1600);
        }
    };

    @SuppressWarnings("deprecation") // Android 6–12 use the original overload.
    private static UsbDevice usbDevice(Intent intent) {
        if (Build.VERSION.SDK_INT>=33)
            return intent.getParcelableExtra(UsbManager.EXTRA_DEVICE,UsbDevice.class);
        return intent.getParcelableExtra(UsbManager.EXTRA_DEVICE);
    }

    private final BroadcastReceiver events = new BroadcastReceiver() {
        @Override public void onReceive(Context context, Intent intent) {
            if (PERMISSION.equals(intent.getAction())) {
                if (active == null || request == null || intent.getLongExtra(EXTRA_ID, -1) != active.id) return;
                received = true;
            } else {
                UsbDevice changed=null;
                try { changed=usbDevice(intent); }
                catch (RuntimeException ignored) { /* recheck every device below */ }
                if (changed!=null && changed.getVendorId()!=CameraReader.SONY) return;
                attachLaunch=false;
                invalidate();
                seen = null;
            }
            if (resumed) update();
        }
    };

    @Override protected void onCreate(Bundle saved) {
        super.onCreate(saved);
        reader = new CameraReader(getApplicationContext());
        buildUi();
        IntentFilter filter = new IntentFilter(PERMISSION);
        filter.addAction(UsbManager.ACTION_USB_DEVICE_ATTACHED);
        filter.addAction(UsbManager.ACTION_USB_DEVICE_DETACHED);
        if (Build.VERSION.SDK_INT >= 33) registerReceiver(events, filter, Context.RECEIVER_NOT_EXPORTED);
        else registerReceiver(events, filter);
        registered = true;
        if (saved==null) takeLaunch(getIntent());
    }

    private void takeLaunch(Intent i) {
        if (i!=null && UsbManager.ACTION_USB_DEVICE_ATTACHED.equals(i.getAction())) {
            invalidate();
            seen=null;
            attachLaunch=(i.getFlags() & Intent.FLAG_ACTIVITY_LAUNCHED_FROM_HISTORY)==0;
            if (resumed) update();
        }
        readOnce=i!=null && i.getComponent()!=null &&
                (i.getFlags() & Intent.FLAG_ACTIVITY_LAUNCHED_FROM_HISTORY)==0 &&
                (getPackageName()+".ReadOnce").equals(i.getComponent().getClassName());
    }

    @Override protected void onNewIntent(Intent intent) {
        super.onNewIntent(intent);
        takeLaunch(intent);
        if (resumed) runLaunch();
    }

    private void runLaunch() {
        if (!readOnce) return;
        readOnce=false;
        if (active==null && seen!=null && seen.link==Link.READY) {
            if (CameraReader.busy()) {
                previous=false;
                result=new Result("本次未开始","上次检查还在释放连接，稍后请重新点击。");
                render();
            } else check();
        }
    }

    @Override public void dump(String prefix, java.io.FileDescriptor fd,
                               java.io.PrintWriter writer, String[] args) {
        writer.println(prefix+"RX1CHECK 0.04.04 "+(resumed?"foreground":"paused")+" attempts="+reads+" openedByAttach="+attachLaunch);
        if (seen==null) return;
        if (resumed) writer.println(prefix+"RX1CHECK "+seen.link.name()+" granted="+seen.permission);
        if (!resumed && !previous) return;
        if (active!=null) writer.println(prefix+"RX1CHECK "+(request!=null?"permission":"reading"));
        if (result!=null) {
            String tag=previous?"RX1LAST ":"RX1CHECK ";
            writer.println(prefix+tag+result.title+" "+result.detail);
            for (String row : result.functions.split("\n")) writer.println(prefix+tag+row);
        }
    }

    @Override protected void onResume() {
        super.onResume();
        resumed = true;
        main.removeCallbacks(poll);
        poll.run();
        runLaunch();
    }

    @Override protected void onPause() {
        resumed = false;
        main.removeCallbacks(poll);
        // Drop in-flight reads. Only a completed summary can survive as history.
        keepAwake(false);
        if (request == null) {
            if (active!=null) invalidate();
            previous=result!=null;
        }
        super.onPause();
    }

    @Override protected void onStop() {
        // Some manufacturers use a full-screen system USB consent activity.
        // A grant can only advance on a fresh foreground check of the same attachment.
        if (request == null && active!=null) invalidate();
        super.onStop();
    }

    @Override protected void onDestroy() {
        if (registered) unregisterReceiver(events);
        invalidate();
        main.removeCallbacksAndMessages(null);
        super.onDestroy();
    }

    private void invalidate() {
        keepAwake(false);
        if (active != null) active.valid = false;
        active = null;
        if (request != null) request.cancel();
        request = null;
        received = false;
        result = null;
        previous=false;
    }

    private void keepAwake(boolean on) {
        if (on) getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        else getWindow().clearFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
    }

    private void update() {
        Seen current = reader.current();
        if (seen!=null && !current.same(seen)) attachLaunch=false;
        if (!current.same(seen) || (seen.permission && !current.permission)
                || (active == null && !seen.permission && current.permission)) invalidate();
        seen = current;
        if (active != null && request != null && (received || seen.permission)) {
            request.cancel();
            request = null;
            if (seen.permission) beginRead(active);
            else end(active, CameraReader.denied());
        }
        render();
    }

    private void check() {
        if (!resumed || active != null || CameraReader.busy()) return;
        Seen before = seen;
        update();
        if (seen.link != Link.READY || !seen.same(before)) return;
        result = null;
        previous=false;
        final Run run = new Run(seen);
        active = run;
        if (seen.permission) {
            beginRead(run);
            return;
        }
        Intent reply = new Intent(PERMISSION).setPackage(getPackageName()).putExtra(EXTRA_ID, run.id);
        try {
            request = PendingIntent.getBroadcast(this, 0, reply, PendingIntent.FLAG_IMMUTABLE |
                    PendingIntent.FLAG_ONE_SHOT | PendingIntent.FLAG_CANCEL_CURRENT);
            reader.manager.requestPermission(seen.device, request);
            main.postDelayed(() -> {
                if (active == run && request != null)
                    end(run, new Result("等待授权超时", "回到应用后请检查系统授权状态，必要时重新点击。"));
            }, 60000);
            render();
        } catch (RuntimeException failed) {
            end(run, new Result("无法申请 USB 授权", "请确认 OTG 已开启，并重新检查连接。"));
        }
    }

    private void beginRead(Run run) {
        keepAwake(true);
        reads++;
        render();
        main.postDelayed(() -> {
            if (active == run) end(run, new Result("等候相机回复超时", "已放弃本轮结果。系统可能仍在释放连接，请勿连续重试。"));
        }, 18000);
        new Thread(() -> {
            Result answer = reader.read(run.target, run);
            main.post(() -> {
                if (!resumed || active != run) return;
                update();
                if (active == run) end(run, answer);
            });
        }, "RX1-MTP-info").start();
    }

    private void end(Run run, Result answer) {
        if (active != run) return;
        invalidate();
        result = answer;
        if (resumed) render();
    }

    private void render() {
        boolean ready = seen.link == Link.READY;
        String heading = seen.link.title, hint = seen.link.hint;
        if (active != null) {
            heading = request != null ? "等待 USB 授权" : "正在核对属性";
            hint = request != null ? "请确认手机的系统授权提示。" : "请保持连接，等待读取结束。";
        } else if (result != null) {
            heading = previous ? "上次检查记录" : result.title;
            hint = previous ? result.title+"。这是先前的记录，请重新检查以确认当前状态。" : result.detail;
        } else if (ready && seen.permission) hint = "已获 USB 授权。点击下方按钮核对相机声明的属性读写权限。";
        if (!title.getText().toString().equals(heading)) title.setText(heading);
        title.setTextColor(previous ? MUTED : result!=null && result.matched ? INK : ACCENT);
        message.setText(hint);
        link.setText(ready ? "标准影像接口" : seen.link.title);
        grant.setText(!ready ? "未申请" : seen.permission ? "已获得" : request != null ? "等待确认" : "未获得");
        model.setText(result == null ? "未读取" : (previous?"上次  ":"")+result.model);
        boolean hasReport = result != null && "DSC-RX1".equals(result.model);
        caps.setText(hasReport ? result.functions : "");
        report.setVisibility(hasReport ? View.VISIBLE : View.GONE);
        start.setVisibility(ready ? View.VISIBLE : View.GONE);
        boolean waiting = CameraReader.busy();
        start.setEnabled(active == null && !waiting);
        start.setText(active != null ? "检查中…" : waiting ? "等待系统释放连接…" :
                result != null ? "重新检查" : seen.permission ? "检查属性" : "确认是 RX1，授权并检查");
    }

    private int dp(int n) { return Math.round(n * getResources().getDisplayMetrics().density); }
    private LinearLayout group(boolean row) {
        LinearLayout view = new LinearLayout(this);
        view.setOrientation(row ? LinearLayout.HORIZONTAL : LinearLayout.VERTICAL);
        view.setGravity(Gravity.CENTER_VERTICAL);
        return view;
    }

    private TextView text(LinearLayout parent, String value, int size, int color, int top) {
        TextView v = new TextView(this);
        v.setText(value);
        v.setTextSize(size);
        v.setTextColor(color);
        v.setLineSpacing(dp(3), 1f);
        LinearLayout.LayoutParams params = new LinearLayout.LayoutParams(-2, -2);
        params.topMargin = dp(top);
        parent.addView(v, params);
        return v;
    }

    private GradientDrawable bg(int color, int radius) {
        GradientDrawable x = new GradientDrawable();
        x.setColor(color); x.setCornerRadius(dp(radius));
        return x;
    }

    private TextView line(LinearLayout box, String name) {
        LinearLayout row = group(true);
        box.addView(row, -1, -2);
        TextView label = text(row, name, 14, MUTED, 9);
        label.setMinWidth(dp(100));
        TextView value = text(row, "", 15, INK, 9);
        value.setGravity(Gravity.END);
        LinearLayout.LayoutParams params = (LinearLayout.LayoutParams) value.getLayoutParams();
        params.width = 0; params.weight = 1;
        return value;
    }

    private void buildUi() {
        ScrollView scroll = new ScrollView(this);
        scroll.setFillViewport(true);
        LinearLayout page = group(false);
        page.setGravity(Gravity.TOP);
        page.setPadding(dp(22), dp(24), dp(22), dp(24));
        scroll.addView(page, -1, -2);
        LinearLayout brand = group(true);
        ImageView dial = new ImageView(this);
        dial.setImageResource(R.drawable.ic_dial);
        brand.addView(dial, dp(36), dp(36));
        text(brand, "   RX1    /    属性检查", 17, INK, 0).setTypeface(Typeface.DEFAULT_BOLD);
        page.addView(brand, -1, -2);
        title = text(page, "", 25, ACCENT, 22);
        title.setTypeface(Typeface.DEFAULT_BOLD);
        title.setAccessibilityLiveRegion(View.ACCESSIBILITY_LIVE_REGION_POLITE);
        message = text(page, "", 15, MUTED, 8);
        LinearLayout box = group(false);
        box.setBackground(bg(0xff20262a, 16));
        box.setPadding(dp(16), dp(6), dp(16), dp(16));
        LinearLayout.LayoutParams info = new LinearLayout.LayoutParams(-1, -2);
        info.topMargin = dp(18);
        page.addView(box, info);
        link = line(box, "USB 连接");
        grant = line(box, "系统授权");
        model = line(box, "相机回复");
        report = group(false);
        box.addView(report, -1, -2);
        text(report, "标准属性  /  建立连接前后", 14, OK, 16).setTypeface(Typeface.DEFAULT_BOLD);
        caps = text(report, "", 16, INK, 6);
        caps.setLineSpacing(dp(6), 1);
        start = new Button(this);
        start.setBackground(bg(ACCENT, 12));
        start.setTextColor(0xff191d21);
        start.setTextSize(16);
        start.setMinHeight(dp(52));
        start.setOnClickListener(view -> check());
        LinearLayout.LayoutParams button = new LinearLayout.LayoutParams(-1, -2);
        button.topMargin = dp(18);
        page.addView(start, button);
        text(page, "只读检查  ·  0.04.04", 14, INK, 20).setTypeface(Typeface.DEFAULT_BOLD);
        text(page, "只查 27 项公开属性中相机列出的项目，其他项仅按标准名称分类。不会读取照片或修改设置。此版不加载背盘 ISO。", 14, MUTED, 5);
        setContentView(scroll);
    }
}
