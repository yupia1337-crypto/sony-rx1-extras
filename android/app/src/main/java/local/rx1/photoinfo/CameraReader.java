package local.rx1.photoinfo;

import android.content.Context;
import android.content.pm.PackageManager;
import android.hardware.usb.UsbConstants;
import android.hardware.usb.UsbDevice;
import android.hardware.usb.UsbDeviceConnection;
import android.hardware.usb.UsbManager;
import android.hardware.usb.UsbInterface;
import android.hardware.usb.UsbEndpoint;
import java.util.concurrent.atomic.AtomicBoolean;
import static local.rx1.photoinfo.Survey.*;

/** Select a single public still-image interface. Never detach a kernel driver. */
final class CameraReader {
    static final int SONY = 0x054c;
    final UsbManager manager;
    private final boolean host;
    private static final AtomicBoolean IN_USE = new AtomicBoolean();

    CameraReader(Context context) {
        host = context.getPackageManager().hasSystemFeature(PackageManager.FEATURE_USB_HOST);
        manager = context.getSystemService(UsbManager.class);
    }

    static final class Seen {
        final Link link;
        final UsbDevice device;
        final boolean permission;

        Seen(Link link, UsbDevice device, boolean permission) {
            this.link = link; this.device = device; this.permission = permission;
        }

        boolean same(Seen other) {
            if (other == null || link != other.link) return false;
            if (device == null || other.device == null) return device == other.device;
            return device.getDeviceId() == other.device.getDeviceId()
                    && device.getProductId() == other.device.getProductId()
                    && device.getDeviceName().equals(other.device.getDeviceName());
        }
    }

    Seen current() {
        if (!host) return new Seen(Link.OFF, null, false);
        if (manager == null) return new Seen(Link.ERROR, null, false);
        try {
            UsbDevice chosen = null;
            for (UsbDevice d : manager.getDeviceList().values()) {
                if (d.getVendorId() != SONY) continue;
                if (chosen != null) return new Seen(Link.MANY, null, false);
                chosen = d;
            }
            if (chosen == null) return new Seen(Link.EMPTY, null, false);
            boolean disk = chosen.getDeviceClass() == UsbConstants.USB_CLASS_MASS_STORAGE;
            boolean image = chosen.getDeviceClass() == UsbConstants.USB_CLASS_STILL_IMAGE;
            boolean hidOnly=chosen.getInterfaceCount()>0;
            for (int i = 0; i < chosen.getInterfaceCount(); i++) {
                int type = chosen.getInterface(i).getInterfaceClass();
                hidOnly &= type == UsbConstants.USB_CLASS_HID;
                disk |= type == UsbConstants.USB_CLASS_MASS_STORAGE;
                image |= type == UsbConstants.USB_CLASS_STILL_IMAGE;
            }
            Link link = classify(true, 1, chosen.getProductName(), disk, image);
            if (link==Link.OTHER && hidOnly) link=Link.HID;
            return new Seen(link, chosen, link == Link.READY && manager.hasPermission(chosen));
        } catch (RuntimeException unavailable) {
            return new Seen(Link.ERROR, null, false);
        }
    }

    private static UsbInterface select(UsbDevice device) {
        UsbInterface selected=null;
        for (int i=0;i<device.getInterfaceCount();i++) {
            UsbInterface it=device.getInterface(i);
            if (it.getInterfaceClass()!=UsbConstants.USB_CLASS_STILL_IMAGE) continue;
            if (selected!=null || it.getInterfaceSubclass()!=1 || it.getInterfaceProtocol()!=1) return null;
            selected=it;
        }
        return selected;
    }

    private static UsbEndpoint endpoint(UsbInterface it, int direction) {
        UsbEndpoint found=null;
        for (int i=0;i<it.getEndpointCount();i++) {
            UsbEndpoint ep=it.getEndpoint(i);
            if (ep.getType()!=UsbConstants.USB_ENDPOINT_XFER_BULK || ep.getDirection()!=direction) continue;
            if (found!=null) return null;
            found=ep;
        }
        return found;
    }

    interface Active { boolean valid(); }

    static boolean busy() { return IN_USE.get(); }

    static Result changed() { return new Result("连接已变化", "请重新确认相机后再试。"); }
    static Result denied() { return new Result("尚未获得 USB 授权", "如需检查，请再次点击并允许应用访问相机。"); }

    Result read(Seen requested, Active ticket) {
        if (!IN_USE.compareAndSet(false, true))
            return new Result("上次检查还未结束", "请稍后重试。");
        try {
            Seen now = current();
            if (!ticket.valid() || now.link != Link.READY || !now.same(requested)) return changed();
            if (!now.permission) return denied();
            UsbInterface photo=select(now.device);
            if (photo==null) return new Result("未确认单一标准影像接口","请核对相机 USB 连接为 MTP。");
            UsbEndpoint in=endpoint(photo,UsbConstants.USB_DIR_IN);
            UsbEndpoint out=endpoint(photo,UsbConstants.USB_DIR_OUT);
            if (in==null || out==null) return new Result("影像接口不可用","本次未开始属性查询。");
            UsbDeviceConnection connection = manager.openDevice(now.device);
            if (connection == null)
                return new Result("手机未能打开相机", "请退出正在使用相机的导入应用后重试。");
            boolean claimed = false;
            try {
                if (!ticket.valid()) return changed();
                claimed=connection.claimInterface(photo,false);
                if (!claimed) return new Result("未取得影像接口","系统授权已通过，但接口申请失败。重连时如有提示，请选择「RX1 属性检查」。");
                return StandardPhotoCheck.inspect(new StandardPhotoCheck.Link() {
                    public boolean active() { return ticket.valid(); }
                    public int send(byte[] data) {
                        return connection.bulkTransfer(out,data,data.length,2200);
                    }
                    public int receive(byte[] buffer) {
                        return connection.bulkTransfer(in,buffer,buffer.length,2400);
                    }
                });
            } finally {
                try { if (claimed) connection.releaseInterface(photo); }
                finally { connection.close(); }
            }
        } catch (SecurityException denied) {
            return denied();
        } catch (RuntimeException failure) {
            return new Result("本次读取未完成", "请核对 USB 模式和连接状态。");
        } finally {
            IN_USE.set(false);
        }
    }
}
