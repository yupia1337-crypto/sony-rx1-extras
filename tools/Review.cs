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
        }
        Console.WriteLine("Desktop checks passed: " + Messages.Count + " states and 5 dialogs in both languages.");
    }

    [STAThread]
    static void Main(string[] args)
    {
        Directory.CreateDirectory(args[0]);
        try { new Desktop().Check(args[0]); }
        catch (Exception e) { Console.Error.WriteLine(e.ToString()); Environment.ExitCode = 1; }
    }
}
