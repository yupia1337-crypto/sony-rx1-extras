package local.rx1.photoinfo;

import java.util.Locale;

/** Only standard descriptions. Never turn an advertised property operation into a claim about ISO. */
final class Survey {
    enum Link {
        OFF("系统未声明 USB 主机支持", "请确认手机支持 USB OTG。"),
        ERROR("暂时无法读取 USB 列表", "请返回应用再试。"),
        EMPTY("等待连接 RX1", "将开机的 RX1 用原数据线接到手机 OTG 转接头。"),
        MANY("检测到多台索尼设备", "只保留一台 RX1。"),
        DIFFERENT("检测到其他型号", "本次只检查初代 DSC-RX1。"),
        DISK("大容量存储", "当前是磁盘连接。先停止读写，在手机中弹出存储设备后再断线。"),
        MIXED("同时发现存储与影像接口", "为避免占用已挂载的磁盘，本次不打开连接。"),
        HID("正在等待影像接口", "已看到索尼设备。若 RX1 尚未开机，请保持接线并开机，等待 MTP 连接。"),
        OTHER("未见标准影像接口", "系统列出了索尼设备，但暂时无法用 MTP 检查。"),
        READY("已发现影像接口", "确认接入的是一代 RX1，点击下方按钮。若弹出 USB 访问提示，请选择允许。");

        final String title, hint;
        Link(String title, String hint) { this.title = title; this.hint = hint; }
    }

    static String cleaned(String value) {
        if (value == null) return "";
        return value.replaceAll("[\\p{Cc}\\p{Cf}]", " ").trim().replaceAll(" +", " ");
    }

    static String normalized(String name) {
        return cleaned(name).toUpperCase(Locale.ROOT).replaceFirst("^SONY +", "");
    }

    static boolean rx1(String name) { return "DSC-RX1".equals(normalized(name)); }

    static Link classify(boolean host, int count, String product, boolean disk, boolean image) {
        if (!host) return Link.OFF;
        if (count < 0) return Link.ERROR;
        if (count == 0) return Link.EMPTY;
        if (count > 1) return Link.MANY;
        if (disk) return image ? Link.MIXED : Link.DISK;
        if (!image) return Link.OTHER;
        String name = normalized(product);
        // Android may supply a generic product name rather than a camera model.
        if (!rx1(name) && name.matches("(DSC|ILCE|ILCA|ILME|SLT|NEX|HDR|DCR|FDR)-[A-Z0-9]+.*"))
            return Link.DIFFERENT;
        return Link.READY;
    }

    static final class Result {
        final String title, detail, model, functions;
        final boolean matched;

        Result(String title, String detail) {
            this(title, detail, "未确认", "未取得", false);
        }

        Result(String title, String detail, String model, String functions, boolean matched) {
            this.title = title;
            this.detail = detail;
            this.model = model;
            this.functions = functions;
            this.matched = matched;
        }

        static Result from(String maker, String model, String functions) {
            String manufacturer = cleaned(maker).toUpperCase(Locale.ROOT);
            if (model == null || cleaned(model).isEmpty())
                return new Result("收到设备信息，型号为空", "已完成标准通信，仍无法核实机型。");
            if (rx1(model) && manufacturer.isEmpty())
                return new Result("型号吻合，未报告厂商", "已收到标准设备信息。厂商字段为空，仅显示型号和功能声明。",
                        "DSC-RX1", functions, false);
            if (!(manufacturer.equals("SONY") || manufacturer.startsWith("SONY ")) || !rx1(model))
                return new Result("机型未确认为 DSC-RX1", "收到设备信息，但厂商或型号与一代 RX1 不匹配。");
            return new Result("已收到 RX1 的回复", "已结束本次读取。以下是相机自报的通用能力，未执行这些操作。",
                    "DSC-RX1", functions, true);
        }
    }

    static String capability(boolean declared) { return declared ? "已声明" : "未声明"; }

    static String functions(boolean describe, boolean read, boolean write, boolean capture) {
        return "查询属性说明　" + capability(describe) +
                "\n读取属性值　　" + capability(read) +
                "\n设置属性值　　" + capability(write) +
                "\n遥控拍摄　　　" + capability(capture);
    }
}
