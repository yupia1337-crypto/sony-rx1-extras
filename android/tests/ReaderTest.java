package local.rx1.photoinfo;

import java.nio.ByteBuffer;
import java.nio.ByteOrder;
import java.nio.charset.StandardCharsets;
import java.util.ArrayDeque;
import java.util.Arrays;
import java.util.EnumSet;
import static local.rx1.photoinfo.PhotoProperties.*;
import static local.rx1.photoinfo.PhotoProperties.Field.*;

/** JVM only. Every exchange is a scripted in-memory fixture, with no USB implementation. */
public final class ReaderTest {
    private static final int INFO=0x1001, BEGIN=0x1002, END=0x1003, DESC=0x1014;
    private static final int SET_ADVERTISED=0x1016, OK=0x2001;
    private static final int[] ALL={INFO,BEGIN,END,DESC,SET_ADVERTISED};
    private static int assertions;

    private static void check(boolean pass, String why) {
        if (!pass) throw new AssertionError(why);
        assertions++;
    }

    private static ByteBuffer buf() {
        return ByteBuffer.allocate(2048).order(ByteOrder.LITTLE_ENDIAN);
    }
    private static byte[] finish(ByteBuffer b) { return Arrays.copyOf(b.array(),b.position()); }
    private static void words(ByteBuffer b,int... values) {
        b.putInt(values.length);
        for (int v:values) b.putShort((short)v);
    }
    private static void text(ByteBuffer b,String s) {
        b.put((byte)(s.length()+1)).put(s.getBytes(StandardCharsets.UTF_16LE)).putShort((short)0);
    }
    private static byte[] identity(String maker,String model,int[] operations,int... fields) {
        ByteBuffer b=buf();
        b.putShort((short)100).putInt(0).putShort((short)100);
        text(b,"camera");
        b.putShort((short)0);
        words(b,operations);
        words(b,0x4002);
        words(b,fields);
        words(b,0x3801);
        words(b,0x3801,0x380b);
        text(b,maker);
        text(b,model);
        text(b,"fixture version");
        text(b,"ignored tail");
        return finish(b);
    }
    private static byte[] rx(int... fields) {
        return identity("Sony Corporation","DSC-RX1",ALL,fields);
    }
    private static byte[] desc(Field f,int flag,int form,int... entries) {
        ByteBuffer b=buf();
        b.putShort((short)f.id).putShort((short)4).put((byte)flag);
        b.putShort((short)100).putShort((short)400).put((byte)form);
        for (int value:entries) b.putShort((short)value);
        return finish(b);
    }
    private static byte[] frame(int type,int code,int seq,byte... payload) {
        return finish(buf().putInt(12+payload.length).putShort((short)type).putShort((short)code)
                .putInt(seq).put(payload));
    }

    /** Reject an unplanned transaction, undocumented property or non-read command immediately. */
    private static final class Fake implements StandardPhotoCheck.Link {
        final ArrayDeque<byte[]> requests=new ArrayDeque<>(), replies=new ArrayDeque<>();
        int received, cancelAt=Integer.MAX_VALUE;
        boolean shortSend;

        Fake expect(int operation,int sequence,Field f) {
            ByteBuffer parameter=buf();
            if (operation==BEGIN) parameter.putInt(1);
            if (operation==DESC) parameter.putInt(f.id);
            requests.add(frame(1,operation,sequence,finish(parameter)));
            return this;
        }
        Fake reply(int seq,int code) { replies.add(frame(3,code,seq)); return this; }
        Fake data(int operation,int seq,byte[] bytes) {
            replies.add(frame(2,operation,seq,bytes));
            return reply(seq,OK);
        }
        Fake info(byte[] bytes) { return expect(INFO,0,null).data(INFO,0,bytes); }
        Fake start() { return expect(BEGIN,0,null).reply(0,OK); }
        Fake inside(byte[] bytes) { return expect(INFO,1,null).data(INFO,1,bytes); }
        Fake query(int seq,Field f,byte[] bytes) {
            return expect(DESC,seq,f).data(DESC,seq,bytes);
        }
        Fake end(int seq) { return expect(END,seq,null).reply(seq,OK); }
        @Override public int send(byte[] block) {
            int op=ByteBuffer.wrap(block).order(ByteOrder.LITTLE_ENDIAN).getShort(6)&65535;
            if (op!=INFO && op!=BEGIN && op!=DESC && op!=END)
                throw new AssertionError("unexpected operation outside the read-only set");
            if (requests.isEmpty() || !Arrays.equals(block,requests.remove()))
                throw new AssertionError("unexpected request or property in fixture");
            return shortSend ? block.length-1 : block.length;
        }
        @Override public int receive(byte[] b) {
            if (replies.isEmpty()) throw new AssertionError("unexpected receive");
            byte[] part=replies.remove();
            System.arraycopy(part,0,b,0,part.length);
            received++;
            return part.length;
        }
        @Override public boolean active() { return received<cancelAt; }
        Survey.Result inspect() {
            Survey.Result result=StandardPhotoCheck.inspect(this);
            check(requests.isEmpty() && replies.isEmpty(),"script was not consumed");
            return result;
        }
    }

    private static void checkPermissions() {
        byte[] enumerated=desc(ISO,1,2,3,100,400,65535);
        check(permission(ISO,enumerated,true)==Mode.WRITABLE,"valid enumeration");
        check(permission(ISO,enumerated,false)==Mode.INCONSISTENT,"no global setter");
        check(permission(ISO,desc(ISO,0,1,100,3200,100),true)==Mode.READ,"range read-only");
        check(permission(ISO,desc(ISO,0,0),false)==Mode.READ,"no setter and no flag");
        check(permission(ISO,desc(ISO,1,0),true)==Mode.WRITABLE,"no form");
        check(permission(ISO,null,true)==Mode.UNKNOWN,"no description");
        check(permission(ISO,desc(WB,1,0),true)==Mode.UNKNOWN,"wrong property");
        check(permission(ISO,desc(ISO,2,0),true)==Mode.UNKNOWN,"unknown flag");
        check(permission(ISO,desc(ISO,1,7),true)==Mode.UNKNOWN,"unexpected form");
        check(permission(ISO,desc(ISO,1,0,100),true)==Mode.UNKNOWN,"trailing bytes");
        check(permission(ISO,desc(ISO,1,1,100,200),true)==Mode.UNKNOWN,"range missing step");
        check(permission(ISO,desc(ISO,1,2,65535),true)==Mode.UNKNOWN,"oversized enumeration");
        byte[] signed=desc(ISO,1,0);
        signed[2]=3;
        check(permission(ISO,signed,true)==Mode.UNKNOWN,"wrong ISO type");
        for (int n=0;n<enumerated.length;n++)
            check(permission(ISO,Arrays.copyOf(enumerated,n),true)==Mode.UNKNOWN,"truncated enumeration "+n);
        ByteBuffer size=buf().putShort((short)SIZE.id).putShort((short)65535).put((byte)0);
        text(size,"640x480"); text(size,"800x600"); size.put((byte)0);
        check(permission(SIZE,finish(size),true)==Mode.READ,"string property");
    }

    private static void checkResults() {
        byte[] info=rx(WB.id,ISO.id,ISO.id,0x5011,0x501e,0x501f);
        Info listed=identify(info);
        check(listed.rx1 && listed.listed.equals(EnumSet.of(ISO,WB)),"filter and deduplicate");
        Survey.Result r=new Fake().info(info).start().inside(info).query(2,ISO,desc(ISO,1,0))
                .query(3,WB,desc(WB,0,0)).end(4).inspect();
        check(r.matched && r.model.equals("DSC-RX1"),"full response");
        check(r.functions.contains("标为可写　感光度 ISO") && r.functions.contains("标为只读　白平衡"),"separate flags");
        check(!r.functions.contains("ignored tail") && !r.functions.contains("fixture version"),"no unrelated text");
        r=new Fake().info(rx(0x5011,0x501e)).start().inside(rx(0x5011,0x501e)).end(2).inspect();
        check(r.functions.contains("本次未列出"),"no query for unlisted ISO");
        for (String model:new String[]{"DSC-RX1RM3","DSC-RX100","DSC",""}) {
            r=new Fake().info(identity("Sony",model,ALL,ISO.id)).inspect();
            check(!r.matched,"exact RX1 only");
        }
        check(!new Fake().info(identity("Other","DSC-RX1",ALL,ISO.id)).inspect().matched,"wrong maker");
        for (int[] incomplete:new int[][]{{INFO,DESC,SET_ADVERTISED},{INFO,BEGIN,END,SET_ADVERTISED}}) {
            byte[] id=identity("Sony","DSC-RX1",incomplete,ISO.id);
            Fake incompleteCheck=new Fake().info(id);
            if (incomplete[1]==BEGIN) incompleteCheck.start().inside(id).end(2);
            r=incompleteCheck.inspect();
            check(!r.matched && r.functions.contains("读写性未知"),"missing required capabilities");
        }
        r=new Fake().info(identity("Sony","DSC-RX1",new int[]{INFO,BEGIN,END,DESC},ISO.id))
                .start().inside(identity("Sony","DSC-RX1",new int[]{INFO,BEGIN,END,DESC},ISO.id))
                .query(2,ISO,desc(ISO,1,0)).end(3).inspect();
        check(!r.matched && r.functions.contains("声明不一致"),"no false writable flag");
        r=new Fake().info(rx(ISO.id,WB.id)).start().inside(rx(ISO.id,WB.id)).expect(DESC,2,ISO).reply(2,0x200a)
                .query(3,WB,desc(WB,0,0)).end(4).inspect();
        check(!r.matched && r.functions.contains("读写性未知") && r.functions.contains("标为只读　白平衡"),"partial reply");
    }

    private static void checkTransport() {
        Fake f=new Fake();
        f.cancelAt=0;
        check(!f.inspect().matched,"cancelled before first request");
        f=new Fake().info(rx(ISO.id)).start().end(1);
        f.cancelAt=3;
        check(!f.inspect().matched,"cancel after open closes own session");
        f=new Fake().info(rx(ISO.id,WB.id)).start().inside(rx(ISO.id,WB.id)).query(2,ISO,desc(ISO,0,0)).end(3);
        f.cancelAt=7;
        Survey.Result r=f.inspect();
        check(!r.matched && r.functions.contains("标为只读　感光度 ISO") && r.functions.contains("未确认　白平衡"),
                "cancel after one property keeps partial result");
        f=new Fake().info(rx(ISO.id)).expect(BEGIN,0,null).reply(0,0x201e);
        check(!f.inspect().matched,"open refused does not close another session");
        f=new Fake().info(rx(ISO.id)).start().inside(rx(ISO.id)).query(2,ISO,desc(ISO,1,0)).expect(END,3,null).reply(3,0x2002);
        check(!f.inspect().matched,"close not acknowledged");
        f=new Fake().expect(INFO,0,null);
        f.shortSend=true;
        check(!f.inspect().matched,"short send");
        byte[] header=frame(2,INFO,0,rx(ISO.id));
        f=new Fake().expect(INFO,0,null);
        f.replies.add(new byte[0]);
        f.replies.add(Arrays.copyOf(header,12));
        f.replies.add(Arrays.copyOfRange(header,12,header.length));
        f.reply(0,OK).start().inside(rx(ISO.id)).query(2,ISO,desc(ISO,0,0)).end(3);
        check(f.inspect().matched,"split header after terminating packet");
        byte[] huge=frame(2,INFO,0);
        ByteBuffer.wrap(huge).order(ByteOrder.LITTLE_ENDIAN).putInt(65537);
        for (byte[] bad:new byte[][]{new byte[8],huge,frame(2,INFO,1),frame(2,DESC,0),frame(1,INFO,0)}) {
            f=new Fake().expect(INFO,0,null);
            f.replies.add(bad);
            check(!f.inspect().matched,"malformed header or transaction");
        }
        check(!new Fake().info(new byte[3]).inspect().matched,"short identity");
        check(!new Fake().info(new byte[18]).inspect().matched,"truncated identity arrays");
        f=new Fake().info(rx(ISO.id)).start().inside(rx(ISO.id)).expect(DESC,2,ISO);
        f.replies.add(frame(2,DESC,3,desc(ISO,1,0)));
        r=f.inspect();
        check(!r.matched && r.functions.contains("读写性未知"),"mismatched response is not writable");
        check(r.detail.contains("未确认会话结束"),"out of sync reports missing close");
    }

    private static void checkPhaseChange() {
        check(ISO.id==0x500f && POWER.id==0x5001 && Field.values().length==27,"public field IDs and scope");
        byte[] power={1,80,2,0,0,100,60,1,0,100,1};
        check(permission(POWER,power,true)==Mode.READ,"unsigned byte battery range");
        check(permission(POWER,desc(POWER,0,0),true)==Mode.UNKNOWN,"wrong battery type");
        byte[] bad=power.clone(); bad[4]=1;
        check(permission(POWER,bad,true)==Mode.INCONSISTENT,"battery writable is a conflict");
        byte[] first=rx(0x5001,0x5011), later=rx(0x5001,0x500f,0x5011);
        Survey.Result r=new Fake().info(first).start().inside(first).query(2,POWER,power).end(3).inspect();
        check(r.matched && r.functions.contains("所查 27 项的名单一致") &&
                r.functions.contains("ISO　本次未列出") && r.functions.contains("标为只读　电池电量") &&
                r.functions.contains("标为可写　无") && r.functions.contains("1/27 项匹配，合计 2 条"),"same battery-only list");
        r=new Fake().info(first).start().inside(later).query(2,ISO,desc(ISO,1,0))
                .query(3,POWER,power).end(4).inspect();
        check(r.matched && r.functions.contains("新增　感光度 ISO") && r.functions.contains("ISO　标为可写")
                && r.detail.contains("未恢复背盘"),"new ISO advertised after first list, no restoration claim");
        r=new Fake().info(later).start().inside(first).query(2,POWER,power).end(3).inspect();
        check(r.matched && r.functions.contains("减少　感光度 ISO") && r.functions.contains("ISO　本次未列出"),
                "do not query a field removed inside the session");
        r=new Fake().info(rx()).start().inside(rx(0x500f)).query(2,ISO,desc(ISO,0,0)).end(3).inspect();
        check(r.matched && r.functions.contains("ISO　标为只读"),"empty outside can still expose ISO inside");
        r=new Fake().info(later).start().expect(INFO,1,null).reply(1,0x2005).end(2).inspect();
        check(!r.matched && r.functions.contains("会话内　未核实") && !r.functions.contains("标为可写"),
                "failed second list cannot produce permissions");
        r=new Fake().info(first).start().inside(identity("Sony","DSC-RX1RM2",ALL,0x500f)).end(2).inspect();
        check(!r.matched && !r.model.equals("DSC-RX1") && !r.functions.contains("ISO"),"second identity changed");
        r=new Fake().info(first).start().inside(new byte[]{1,2}).end(2).inspect();
        check(!r.matched && r.functions.contains("会话内　未核实"),"truncated second list closes own session");
        r=new Fake().info(rx(0x500f)).start().inside(identity("Sony","DSC-RX1",new int[]{INFO,BEGIN,END,DESC},0x500f))
                .query(2,ISO,desc(ISO,1,0)).end(3).inspect();
        check(!r.matched && r.functions.contains("声明不一致"),"post-open setter status controls the result");
        r=new Fake().info(rx(0x500f)).start().inside(rx(0x5011)).end(2).inspect();
        check(r.matched && r.functions.contains("会话内　0/27") && r.title.contains("均未列出"),"no match after open");
    }

    private static void checkLabelsOnly() {
        byte[] power={1,80,2,0,0,100,60,1,0,100,1};
        byte[] data=rx(0x5001,0xd401,0xd402,0xd406,0xd407);
        check(identify(data).other==4 && identify(data).names.isEmpty(),"do not assume MTP from overlapping identifiers");
        Survey.Result mixed=new Fake().info(data).start().inside(data).query(2,POWER,power).end(3).inspect();
        check(mixed.functions.contains("与 MTP 同号（含义待定）") && mixed.functions.contains("未分类 4 条")
                && mixed.functions.contains("未确认 MTP 标识") && mixed.functions.contains("标准 → 标准"),"guard ambiguous extension IDs");
        ByteBuffer.wrap(data).order(ByteOrder.LITTLE_ENDIAN).putInt(2,6);
        Info info=identify(data);
        check(info.names.equals(EnumSet.of(Label.SYNC,Label.NAME,Label.VERSION,Label.TYPE)) &&
                info.reportedCount==5 && info.listed.equals(EnumSet.of(POWER)) && info.other==0,"classify MTP labels separately");
        Survey.Result r=new Fake().info(data).start().inside(data).query(2,POWER,power).end(3).inspect();
        check(r.matched && r.functions.contains("同步伙伴、设备显示名、连接端版本信息、设备类型") &&
                r.functions.contains("标为可写　无"),"never request descriptors for labels");
        check(r.functions.contains("MTP 标准标识") && !r.functions.contains("含义待定"),"independent protocol check");
        byte[] changed=rx(0x5001,0x5001,0x5011,0x501d,0x501e,0x501f,0x0000);
        r=new Fake().info(data).start().inside(changed).query(2,POWER,power).end(3).inspect();
        check(r.matched && r.functions.contains("未分类 1 条") && r.functions.contains("重复 1 条") &&
                r.functions.contains("日期时间、上传地址、作者、版权信息") &&
                r.functions.contains("连接前其他项") && !r.functions.contains("0x"),"only known names and counts");
        byte[] labels=rx(0xd403,0xd404,0xd405,0xd410,0xd411,0xd412);
        ByteBuffer.wrap(labels).order(ByteOrder.LITTLE_ENDIAN).putInt(2,6);
        r=new Fake().info(labels).start().inside(labels).end(2).inspect();
        check(r.matched && r.functions.contains("音量、格式排序、设备图标、播放速率、播放对象、播放位置索引")
                && r.functions.contains("0/27 项匹配"),"media labels must not trigger property queries");
    }

    // Reproduce only the observed counts and class overlaps, never raw device data.
    // The last entry is a synthetic placeholder, not an assertion about the camera.
    private static void checkObservedShape() {
        byte[] p={1,80,2,0,0,100,60,1,0,100,1};
        byte[] a=rx(0xd407,0x5001,0xd402,0xd406,0x0000);
        byte[] b=rx(0x5001,0xd406,0xd402,0x0000,0xd407);
        Survey.Result r=new Fake().info(a).start().inside(b).query(2,POWER,p).end(3).inspect();
        check(r.matched && r.functions.contains("会话前　1/27 项匹配，合计 5 条") &&
                r.functions.contains("会话内　1/27 项匹配，合计 5 条"),"same counts across phases");
        check(r.functions.contains("ISO　本次未列出") && r.functions.contains("标为可写　无")
                && r.functions.contains("标为只读　电池电量"),"report describes the subset only");
        check(r.functions.contains("未分类 4 条") &&
                r.functions.contains("与 MTP 同号（含义待定）　设备显示名、连接端版本信息、设备类型"),
                "numeric overlap does not identify a standard field");
        check(!r.functions.contains("连接前其他项") && r.functions.contains("协议　未确认 MTP 标识"),
                "reordering does not imply a change");
        check(!r.functions.contains("0x") && !r.functions.contains("ignored tail") && !r.functions.contains("Sony Corporation"),
                "report contains only labels, flags and counts");
        byte[] changed=rx(0x5001,0xd406,0xd402,0xd402,0xd407);
        ByteBuffer.wrap(changed).order(ByteOrder.LITTLE_ENDIAN).putShort(23,(short)1);
        r=new Fake().info(a).start().inside(changed).query(2,POWER,p).end(3).inspect();
        check(r.functions.contains("工作模式　标准 → 睡眠") && r.functions.contains("未分类 4 条"),
                "the number of distinct overlapping labels is not the number of unclassified entries");
        byte[] ext=rx(0xd402,0x5001);
        ByteBuffer.wrap(ext).order(ByteOrder.LITTLE_ENDIAN).putInt(2,6);
        r=new Fake().info(a).start().inside(ext).query(2,POWER,p).end(3).inspect();
        check(r.functions.contains("连接前其他项　未分类 4 条") && r.functions.contains("协议　未确认 MTP 标识 → MTP 标准标识")
                && r.functions.contains("其他项（仅分类）　设备显示名"),"detect a change in the public extension marker");
        Fake cancelled=new Fake().info(a).start().inside(b).end(2);
        cancelled.cancelAt=5;
        r=cancelled.inspect();
        check(!r.matched && r.functions.contains("未确认　电池电量"),"interruption before any descriptor is not a pass");
        check(Survey.classify(true,1,"DSC-RX1",true,false)==Survey.Link.DISK,"no disk access");
        check(Survey.classify(true,1,"DSC-RX1",true,true)==Survey.Link.MIXED,"no mixed access");
        check(Survey.classify(true,2,"DSC-RX1",false,true)==Survey.Link.MANY,"avoid ambiguous targets");
        check(Survey.classify(true,1,"DSC-RX1RM2",false,true)==Survey.Link.DIFFERENT,"sibling model excluded");
        check(Survey.classify(true,1,"DSC-RX1",false,true)==Survey.Link.READY,"initial model eligible");
    }

    public static void main(String[] args) {
        checkPermissions();
        checkResults();
        checkTransport();
        checkPhaseChange();
        checkLabelsOnly();
        checkObservedShape();
        System.out.println("PASS " + assertions + " JVM assertions on synthetic standard camera metadata only.");
    }
}
