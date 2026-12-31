// Off-screen view checks. No camera, processes, keystrokes or pointer input.
using System;
using System.IO;
using System.Windows;
using System.Windows.Media;
using System.Windows.Media.Imaging;
using System.Windows.Controls;

internal partial class Desktop
{
    static void Save(Grid page, string path)
    {
        var bmp = new RenderTargetBitmap(870,584,96,96,PixelFormats.Pbgra32);
        bmp.Render(page);
        var image = new PngBitmapEncoder();
        image.Frames.Add(BitmapFrame.Create(bmp));
        using (var f = File.Create(path)) image.Save(f);
    }

    void Check(string folder)
    {
        page.Measure(new Size(870,584));
        page.Arrange(new Rect(0,0,870,584));
        foreach (bool english in new [] { false,true }) {
            archive=false;
            en = english;
            string lang = en ? "en" : "zh";
            foreach (var pair in Messages) {
                state = pair.Key;
                busy = state=="apply" || state=="restore" || state=="probe" || state=="status";
                Paint();
                page.UpdateLayout();
                bool enable = state=="original" || state=="restored";
                bool restore = state=="active" || state=="incomplete";
                if (B("Apply").IsEnabled!=enable || B("Restore").IsEnabled!=restore || B("Detect").IsEnabled==busy)
                    throw new Exception(state+" button policy");
                var hint = Get<TextBlock>("Hint");
                var check = new TextBlock { Text=hint.Text, FontFamily=hint.FontFamily, FontSize=hint.FontSize,
                    LineHeight=hint.LineHeight, TextWrapping=TextWrapping.Wrap };
                check.Measure(new Size(hint.ActualWidth,1000));
                if (check.DesiredSize.Height>hint.Height)
                    throw new Exception(lang+" hint overflow: "+state+" "+check.DesiredSize);
                if (state=="absent" || state=="original" || state=="active")
                    Save(page,Path.Combine(folder,lang+"-"+state+".png"));
            }
            busy = false;
            state = "original"; Paint();
            foreach (string mode in new [] {"help","usb","demo","apply","restore"}) {
                Show(mode);
                page.UpdateLayout();
                if (Get<TextBlock>("DialogBody").ActualHeight>410)
                    throw new Exception(lang+" dialog overflow: "+mode);
                if (mode=="help") Save(page,Path.Combine(folder,lang+"-help.png"));
                Dismiss();
            }
            archive=true;
            job=new Job {stage="idle"};
            Paint(); page.UpdateLayout();
            Save(page,Path.Combine(folder,lang+"-backup.png"));
            foreach (var mode in new[]{"backup","help"}) {
                Show(mode); page.UpdateLayout();
                if (Get<TextBlock>("DialogBody").ActualHeight>410) throw new Exception("Backup dialog overflow");
                Dismiss();
            }
            foreach (string s in new[]{"connect","read","saved","decode","scan","error"}) {
                job=new Job { stage=s, done=50, total=946, code="interrupted" };
                busy=s!="error";
                Paint(); page.UpdateLayout();
                if (B("BackUp").IsEnabled==busy || B("WheelTab").IsEnabled==busy)
                    throw new Exception("Backup busy state "+s);
            }
            var data=File.ReadAllText(Path.Combine(folder,"review.json"));
            job=new System.Web.Script.Serialization.JavaScriptSerializer().Deserialize<Job>(data);
            Paint(); page.UpdateLayout();
            if (Get<StackPanel>("FileRows").Children.Count!=17 || !Get<TextBlock>("JobTitle").Text.Contains("16/17"))
                throw new Exception("File list mismatch");
            Save(page,Path.Combine(folder,lang+"-result.png"));
        }
        Console.WriteLine("Desktop checks passed: " + Messages.Count + " wheel states, 8 archive states and 7 dialogs in both languages.");
    }

    [STAThread]
    static void Main(string[] args)
    {
        Directory.CreateDirectory(args[0]);
        try {
            var desktop = new Desktop();
            desktop.Check(args[0]);
            if (args.Length==2) {
                int last=0;
                ArchiveProcess(desktop.root, "extract", args[1], item=>{
                    if (item.stage=="decode") {
                        if (item.done<=last || item.done>item.total) throw new Exception("Invalid progress");
                        last=(int)item.done;
                    }
                    desktop.job=item;
                    desktop.PaintArchive();
                    desktop.page.UpdateLayout();
                });
                if (desktop.job.stage!="result" || !File.Exists(Path.Combine(desktop.job.folder,"report.json")))
                    throw new Exception("Archive process failed");
                Console.WriteLine("Offline app bridge OK: "+desktop.job.kind+" entries="+last+
                    "  "+desktop.Get<TextBlock>("JobTitle").Text);
            }
        }
        catch (Exception e) { Console.Error.WriteLine(e.ToString()); Environment.ExitCode = 1; }
    }
}
