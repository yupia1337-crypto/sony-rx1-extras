package local.rx1.photoinfo;

import java.nio.ByteBuffer;
import java.nio.ByteOrder;
import java.nio.charset.StandardCharsets;
import java.util.EnumSet;
import java.util.Locale;

/** Standard still-image properties only. No vendor properties or write operations. */
final class PhotoProperties {
    enum Field {
        ISO(0x500f, "感光度 ISO"), PROGRAM(0x500e, "曝光程序"), TIME(0x500d, "快门时间"),
        BIAS(0x5010, "曝光补偿"), APERTURE(0x5007, "光圈"), METERING(0x500b, "测光"),
        WB(0x5005, "白平衡"), GAIN(0x5006, "RGB 增益"), FOCUS(0x500a, "对焦模式"),
        DISTANCE(0x5009, "对焦距离"), FOCAL(0x5008, "焦距"), FLASH(0x500c, "闪光"),
        SIZE(0x5003, "画面尺寸"), QUALITY(0x5004, "压缩设置"), DELAY(0x5012, "自拍延时"),
        MODE(0x5013, "拍摄方式"), CONTRAST(0x5014, "对比度"), SHARP(0x5015, "锐度"),
        ZOOM(0x5016, "数码变焦"), EFFECT(0x5017, "照片效果"), BURST(0x5018, "连拍张数"),
        INTERVAL(0x5019, "连拍间隔"), FRAMES(0x501a, "定时拍摄张数"),
        LAPSE(0x501b, "定时拍摄间隔"), AF(0x501c, "对焦区域"),
        POWER(0x5001, "电池电量"), FUNCTION(0x5002, "设备工作模式");
        final int id;
        final String name;
        Field(int id, String name) { this.id=id; this.name=name; }
    }

    // These are names from the public Android MTP table only. They cannot be
    // passed to a USB request and their contents and permissions are never read.
    enum Label {
        DATE(0x5011,"日期时间"), UPLOAD(0x501d,"上传地址"), ARTIST(0x501e,"作者"),
        COPYRIGHT(0x501f,"版权信息"), SYNC(0xd401,"同步伙伴"), NAME(0xd402,"设备显示名"),
        VOLUME(0xd403,"音量"), FORMATS(0xd404,"格式排序"), ICON(0xd405,"设备图标"),
        VERSION(0xd406,"连接端版本信息"), TYPE(0xd407,"设备类型"),
        RATE(0xd410,"播放速率"), ITEM(0xd411,"播放对象"), INDEX(0xd412,"播放位置索引");
        final int id;
        final String text;
        Label(int id,String text) { this.id=id; this.text=text; }
    }

    static final class Info {
        final EnumSet<Field> listed = EnumSet.noneOf(Field.class);
        final EnumSet<Label> names = EnumSet.noneOf(Label.class);
        final EnumSet<Label> overlapping = EnumSet.noneOf(Label.class);
        boolean descriptors, setter, sessions, rx1, standardMtp, mentionsMtp;
        String deviceMode;
        int reportedCount, other, repeats;
        void note(int id, boolean mtp) {
            for (Field f:Field.values()) if (f.id==id) {
                if (!listed.add(f)) repeats++;
                return;
            }
            for (Label label:Label.values()) if (label.id==id) {
                if (id>=0xd000 && !mtp) {
                    overlapping.add(label);
                    other++;
                    return;
                }
                if (!names.add(label)) repeats++;
                return;
            }
            other++;
        }

        String labels() {
            StringBuilder s=new StringBuilder();
            for (Label label:names) {
                if (s.length()>0) s.append("、");
                s.append(label.text);
            }
            if (other>0) s.append(s.length()==0?"":"、").append("未分类 ").append(other).append(" 条");
            if (repeats>0) s.append(s.length()==0?"":"、").append("重复 ").append(repeats).append(" 条");
            return s.length()==0?"无":s.toString();
        }
        String protocol() {
            return standardMtp?"MTP 标准标识":mentionsMtp?"提及 MTP，标识不同":"未确认 MTP 标识";
        }
        String overlaps() {
            StringBuilder s=new StringBuilder();
            for (Label item:overlapping) {
                if (s.length()>0) s.append("、");
                s.append(item.text);
            }
            return s.toString();
        }
    }

    private static ByteBuffer bytes(byte[] data) { return ByteBuffer.wrap(data).order(ByteOrder.LITTLE_ENDIAN); }
    private static int u8(ByteBuffer b) { return b.get() & 255; }
    private static int u16(ByteBuffer b) { return b.getShort() & 65535; }
    private static void advance(ByteBuffer b, int count) {
        if (count < 0 || count > b.remaining()) throw new IllegalArgumentException();
        b.position(b.position()+count);
    }
    private static int count(ByteBuffer b) {
        int n=b.getInt();
        if (n<0 || n>4096 || n>b.remaining()/2) throw new IllegalArgumentException();
        return n;
    }
    private static String name(ByteBuffer b) {
        int n=u8(b);
        if (n==0) return "";
        byte[] s=new byte[2*(n-1)];
        b.get(s);
        if (u16(b)!=0) throw new IllegalArgumentException();
        return new String(s,StandardCharsets.UTF_16LE).trim().toUpperCase(Locale.ROOT);
    }

    static Info identify(byte[] data) {
        ByteBuffer b=bytes(data);
        Info i=new Info();
        advance(b,2);
        i.standardMtp=b.getInt()==6;
        advance(b,2);
        i.mentionsMtp=name(b).contains("MICROSOFT.COM:");
        int mode=u16(b);
        i.deviceMode=mode==0?"标准":mode==1?"睡眠":"其他";
        boolean open=false,close=false;
        for (int n=count(b);n>0;n--) {
            int op=u16(b);
            open|=op==0x1002;
            close|=op==0x1003;
            i.descriptors|=op==0x1014;
            i.setter|=op==0x1016;
        }
        i.sessions=open && close;
        advance(b,2*count(b));
        i.reportedCount=count(b);
        for (int n=i.reportedCount;n>0;n--) i.note(u16(b),i.standardMtp);
        advance(b,2*count(b));
        advance(b,2*count(b));
        String maker=name(b);
        String model=name(b);
        i.rx1=(maker.equals("SONY") || maker.startsWith("SONY ")) && Survey.rx1(model);
        // The remaining version and serial string are neither decoded nor retained.
        return i;
    }

    enum Mode { READ, WRITABLE, INCONSISTENT, UNKNOWN }
    private static void skipValue(ByteBuffer b,int type) {
        if (type==65535) {advance(b,2*u8(b)); return;}
        if (type<1 || type>10) throw new IllegalArgumentException();
        advance(b, 1 << ((type-1)/2));
    }

    static Mode permission(Field f,byte[] data,boolean setter) {
        if (data==null) return Mode.UNKNOWN;
        try {
            ByteBuffer b=bytes(data);
            if (u16(b)!=f.id) return Mode.UNKNOWN;
            int type=u16(b), flag=u8(b);
            if (flag>1 || (f==Field.ISO && type!=4) || (f==Field.POWER && type!=2)) return Mode.UNKNOWN;
            skipValue(b,type); // skip default
            skipValue(b,type); // skip current
            int form=u8(b);
            int extra;
            if (form==0) extra=0;
            else if (form==1) extra=3;
            else if (form==2) extra=u16(b);
            else return Mode.UNKNOWN;
            if (extra>4096) return Mode.UNKNOWN;
            for (int n=0;n<extra;n++) skipValue(b,type);
            if (b.hasRemaining()) return Mode.UNKNOWN;
            if (flag==0) return Mode.READ;
            if (f==Field.POWER) return Mode.INCONSISTENT;
            return setter ? Mode.WRITABLE : Mode.INCONSISTENT;
        } catch (RuntimeException bad) {
            return Mode.UNKNOWN;
        }
    }

    private static String join(EnumSet<Field> fields) {
        StringBuilder result=new StringBuilder();
        for (Field f:fields) {
            if (result.length()>0) result.append("、");
            result.append(f.name);
        }
        return result.length()==0 ? "无" : result.toString();
    }

    static final class Report {
        final Info before;
        private Info info;
        private boolean rechecked;
        final EnumSet<Field> readOnly=EnumSet.noneOf(Field.class);
        final EnumSet<Field> writable=EnumSet.noneOf(Field.class);
        final EnumSet<Field> conflict=EnumSet.noneOf(Field.class);
        Report(Info before) { this.before=before; this.info=before; }
        void inSession(Info current) {
            if (!current.rx1 || rechecked) throw new IllegalArgumentException();
            info=current;
            rechecked=true;
        }
        void accept(Field f, byte[] data) {
            if (!rechecked || !info.listed.contains(f)) return;
            switch(permission(f,data,info.setter)) {
                case READ: readOnly.add(f); break;
                case WRITABLE: writable.add(f); break;
                case INCONSISTENT: conflict.add(f); break;
                default: break;
            }
        }
        Survey.Result present(String note) {
            EnumSet<Field> unknown=info.listed.clone();
            unknown.removeAll(readOnly); unknown.removeAll(writable); unknown.removeAll(conflict);
            String iso=!info.listed.contains(Field.ISO) ? "本次未列出" :
                    writable.contains(Field.ISO) ? "标为可写" : readOnly.contains(Field.ISO) ? "标为只读" :
                    conflict.contains(Field.ISO) ? "声明不一致" : "读写性未知";
            String text="会话前　"+summary(before)+"\n会话内　"+(rechecked?summary(info):"未核实");
            if (rechecked) {
                EnumSet<Field> added=info.listed.clone(), removed=before.listed.clone();
                added.removeAll(before.listed); removed.removeAll(info.listed);
                if (!added.isEmpty()) text+="\n新增　"+join(added);
                if (!removed.isEmpty()) text+="\n减少　"+join(removed);
                if (added.isEmpty() && removed.isEmpty()) text+="\n所查 "+Field.values().length+" 项的名单一致";
            }
            text+="\n"+(rechecked?"ISO　":"会话前 ISO　")+iso;
            if (rechecked) text+="\n标为可写　"+join(writable)+"\n标为只读　"+join(readOnly);
            if (!unknown.isEmpty()) text+="\n未确认　"+join(unknown);
            if (!conflict.isEmpty()) text+="\n声明不一致　"+join(conflict);
            if (rechecked && (before.other!=info.other || before.repeats!=info.repeats ||
                    !before.names.equals(info.names) || !before.overlapping.equals(info.overlapping))) text+="\n连接前其他项　"+before.labels();
            if (info.reportedCount>info.listed.size() || (rechecked && before.reportedCount>before.listed.size()))
                text+="\n其他项（仅分类）　"+info.labels();
            if (!info.overlapping.isEmpty()) text+="\n与 MTP 同号（含义待定）　"+info.overlaps();
            if (rechecked) text+="\n工作模式　"+before.deviceMode+" → "+info.deviceMode+
                    "\n协议　"+(before.protocol().equals(info.protocol())?"":before.protocol()+" → ")+info.protocol();
            boolean complete=rechecked && note.isEmpty() && unknown.isEmpty() && conflict.isEmpty();
            String title=!complete ? "仅取得部分结果" : info.listed.isEmpty() ? "所查属性均未列出" :
                    writable.isEmpty() ? "所查项目没有可写项" : "已读到可写项声明";
            String hint=!note.isEmpty()?note:!complete?"有项目尚未核实，详见下方结果。":
                    "已完成两次清单比对。未写入相机，未恢复背盘 ISO。";
            return new Survey.Result(title,hint,"DSC-RX1",text,complete);
        }
        private String summary(Info i) {
            return i.listed.size()+"/"+Field.values().length+" 项匹配，合计 "+i.reportedCount+" 条";
        }
    }
}
