using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Globalization;
using System.IO;
using System.Reflection;
using System.Text;
using System.Threading.Tasks;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Input;
using System.Windows.Media;
using System.Windows.Markup;
using System.Windows.Shapes;
using FilePath = System.IO.Path;

internal partial class Desktop
{
    readonly Grid page;
    readonly string root = AppDomain.CurrentDomain.BaseDirectory;
    readonly string pref = FilePath.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "sony-rx1-extras", "language.txt");
    readonly string version;
    bool en, busy;
    int example;
    string state = "probe", dialog = "";
    T Get<T>(string name) where T : class { return (T)page.FindName(name); }
    Button B(string name) { return Get<Button>(name); }
    string T(string zh,string english) { return en ? english : zh; }
    static SolidColorBrush Ink(string color) { return (SolidColorBrush)new BrushConverter().ConvertFromString(color); }

    internal Desktop()
    {
        using (Stream stream = Assembly.GetExecutingAssembly().GetManifestResourceStream("Main.xaml"))
            page = (Grid)XamlReader.Load(stream);
        version = File.ReadAllText(FilePath.Combine(root, "VERSION")).Trim();
        en = CultureInfo.CurrentUICulture.TwoLetterISOLanguageName != "zh";
        try { if (File.Exists(pref)) en = File.ReadAllText(pref)=="en"; } catch (IOException) {}
        B("Lang").Click += delegate {
            en = !en;
            try {
                Directory.CreateDirectory(FilePath.GetDirectoryName(pref));
                File.WriteAllText(pref, en ? "en":"zh");
            } catch (IOException) {} catch (UnauthorizedAccessException) {}
            Paint();
        };
        B("Help").Click += delegate { Show("help"); };
        InitArchive();
        B("Demo").Click += delegate { example=0; Show("demo"); };
        B("Detect").Click += async delegate { if (!busy) await Start("status"); };
        B("Apply").Click += delegate { if (CanApply()) Show("apply"); };
        B("Restore").Click += delegate { if (CanRestore()) Show("restore"); };
        B("Cancel").Click += delegate {
            if (dialog=="help") Show("usb");
            else if (dialog=="usb") {
                string file = FilePath.Combine(root, en ? "Guide.en.html" : "Guide.html");
                try { Process.Start(new ProcessStartInfo(file) { UseShellExecute=true }); }
                catch (System.ComponentModel.Win32Exception) {
                    Get<TextBlock>("DialogBody").Text = T("请用浏览器打开 RX1 文件夹中的 Guide.html。","Open Guide.en.html from the RX1 folder in your browser.");
                }
            }
            else Dismiss();
        };
        B("Confirm").Click += async delegate {
            string action = dialog;
            if (action=="demo") { example = (example+1)%4; Show("demo"); return; }
            Dismiss();
            if (action=="backup" && archive && !busy) { await RunArchive("backup",null); return; }
            if ((action=="apply" && CanApply()) || (action=="restore" && CanRestore())) await Start(action);
        };
        Paint();
    }

    bool CanApply() { return !busy && (state=="original" || state=="restored"); }
    bool CanRestore() { return !busy && (state=="active" || state=="incomplete"); }

    void StyleButton(string id, bool enabled, bool main)
    {
        Button b = B(id);
        b.IsEnabled = enabled;
        b.Background = Ink(main ? "#FF8B47" : "#FFFFFF");
        b.BorderBrush = Ink(main ? "#FF8B47" : "#CAD1D8");
    }
    void Paint()
    {
        Get<TextBlock>("Version").Text = "v" + version;
        Get<TextBlock>("Heading").Text = T("背盘直调 ISO","Rear-wheel ISO");
        Get<TextBlock>("Intro").Text = T("取景时转动橙色标出的 DISP 圆盘，逐档调节 ISO。\n选择 AUTO 后，转动背盘仍保持自动。","Turn the highlighted DISP wheel in still view to adjust fixed ISO. Auto ISO stays on AUTO.");
        Get<TextBlock>("Foot").Text = T("换电后重新检测。恢复原厂背盘时，请使用启用时的电脑和 Windows 账户。","Check again after a battery swap. Restore on the same PC and Windows account.");
        B("Lang").Content = T("English","简体中文");
        B("Help").Content = T("使用指南","Quick guide");
        B("Demo").Content = T("▷   离线演示","▷   Offline demo");
        B("Detect").Content = T("检测相机","Detect camera");
        B("Apply").Content = T("启用背盘 ISO","Enable wheel ISO");
        B("Restore").Content = T("恢复原厂背盘","Restore wheel");
        string[] phrases;
        if (!Messages.TryGetValue(state,out phrases)) phrases = Messages["failed"];
        Get<TextBlock>("State").Text = T(phrases[0],phrases[1]);
        Get<TextBlock>("Hint").Text = T(phrases[2],phrases[3]);
        bool normal = state=="original" || state=="active" || state=="restored" || state=="connected" || state=="active_alone";
        Get<Ellipse>("Light").Fill = Ink(busy ? "#3979C9" : normal ? "#16966A" : state=="absent" ? "#8693A1" : "#E16A19");
        StyleButton("Detect",!busy,!CanApply() && state!="incomplete");
        StyleButton("Apply",CanApply(),CanApply());
        StyleButton("Restore",CanRestore(),state=="incomplete");
        B("Help").IsEnabled = B("Demo").IsEnabled = !busy;
        PaintArchive();
    }

    void Show(string mode)
    {
        if (busy) return;
        dialog = mode;
        string title,body,ok;
        bool edit = mode=="apply" || mode=="restore" || mode=="backup";
        if (mode=="backup") {
            title = T("备份应用分区并解包？","Back up the application partition?");
            body = T("请确认相机电量充足、USB 已设为海量存储器，并关闭照片导入软件。\n\n工具会临时切换 USB 服务模式，只读取应用分区。请保持连接，直到相机返回海量存储器模式。\n\n请在系统盘预留 336 MiB。原始镜像和文件清单会保存在当前 Windows 账户下。","Charge the camera, select Mass Storage and close photo import apps.\n\nUSB will briefly switch to service mode to read the application partition. Keep the cable connected until the camera returns to Mass Storage.\n\nAllow 336 MiB on the system drive. The image and file list stay in your Windows profile.");
            ok = T("开始备份","Start backup");
        } else if (mode=="help" && archive) {
            title = T("备份与解包","Backup & Extract");
            body = T("连接相机后点「备份并解包」，或点「打开镜像」选择已有的 application.img。选择文件夹可以整理已解开的文件。\n\n每次新建一个结果文件夹。备份包含应用分区，照片请单独导入。报告中 16/17 表示找到 16 项，可向下滚动查看每一项。\n\n结果位置  %LOCALAPPDATA%\\sony-rx1-extras\\research-output","Choose Back up & extract with a connected camera, Open image for an existing application.img, or Open folder for files already extracted.\n\nEach run has a separate folder. Import photos separately. A 16/17 result means 16 requested files were found. Scroll through the list for details.\n\nLocation  %LOCALAPPDATA%\\sony-rx1-extras\\research-output");
            ok = T("知道了","Got it");
        } else if (mode=="help") {
            title = T("第一次使用","Getting started");
            body = T("1   在相机菜单中选择「设定菜单第 3 页 → USB 连接 → 海量存储器」。确保电量充足，使用数据线只连接一台 RX1。\n\n2   点击「检测相机」。检测通过后，点击「启用背盘 ISO」并确认。操作期间保持连接。\n\n3   看到已启用提示，等读写灯熄灭后安全弹出。选 A 档和 ISO 400，退出菜单，再转动机背 DISP 圆盘。\n\n恢复时，在同一台电脑上检测相机，再选「恢复原厂背盘」。连接异常时点下方「USB 帮助」。","1   Set USB Connection to Mass Storage in Setup. Charge the battery and connect one RX1 with a data cable.\n\n2   Choose Detect camera. When ready, choose Enable wheel ISO and confirm. Keep the cable connected.\n\n3   Once enabled, wait for the access lamp to go out. Safely eject. Select A and ISO 400, leave the menu and turn the rear DISP wheel.\n\nTo undo, detect on this PC and choose Restore wheel. Select USB help for connection issues.");
            ok = T("知道了","Got it");
        } else if (mode=="usb") {
            title = T("电脑识别不到相机？","USB connection help");
            body = T("1   选择 MENU → 设定菜单第 3 页 → USB 连接 → 海量存储器。换一根能传照片的数据线，直连电脑。\n\n2   提示缺少运行库时，将官方 64 位 libusb-1.0.dll 放入 RX1 文件夹的 runtime 目录，重启工具。\n\n3   提示检查驱动时，按 Win + X 打开设备管理器，核对 RX1 的 USB 驱动。图文步骤见使用教程。","1   Select MENU → Setup page 3 → USB Connection → Mass Storage. Use a data cable and a direct USB port.\n\n2   If the USB library is missing, put the official 64-bit libusb-1.0.dll in RX1’s runtime folder and reopen the app.\n\n3   For a driver warning, open Device Manager with Win + X and check the RX1 driver. See the guide for details.");
            ok = T("知道了","Got it");
        } else if (mode=="demo") {
            body = T("固定 ISO     400   →   500   →   640\n每转一格提高 1/3 档。往回转两格，回到 ISO 400。\n\n自动 ISO     AUTO   →   AUTO   →   AUTO\n换回固定 ISO 后，背盘可以继续逐档调节。\n\n这里展示模拟数值。相机设置保持原样。","Fixed ISO      400   →   500   →   640\nEach click adds 1/3 stop. Two clicks back return to ISO 400.\n\nAuto ISO       AUTO   →   AUTO   →   AUTO\nSelect a fixed ISO to adjust it with the wheel again.\n\nThese are simulated values. No camera settings change.");
            title = T("离线演示   /   ISO ","Offline demo   /   ISO ") + new[]{"400","500","640","AUTO"}[example];
            ok = example==2 ? T("切换到 AUTO","Select AUTO") : example==3 ? T("从 400 重新开始","Restart at 400") : T("模拟转一格","Simulate one click");
        } else {
            bool enable = mode=="apply";
            title = enable ? T("启用背盘直调 ISO？","Enable rear-wheel ISO?") : T("恢复原厂背盘？","Restore the original wheel?");
            body = enable ? T("确认仍连接刚才检测的 RX1。工具会临时调整背盘和 ISO 列表，并在本机保存恢复记录。换电后请重新检测。","Keep the same RX1 connected. This temporarily changes the wheel and ISO list and saves a recovery record on this PC. Check again after a battery swap.") :
                T("请确认这是当时启用功能的同一台 RX1。工具将恢复原厂背盘和 ISO 列表，保留当前 ISO 值与配色。","Confirm this is the same RX1 you used to enable the shortcut. This restores the wheel and ISO list while keeping your ISO value and colors.");
            body += T("\n\n完成前请保持相机开机并连接数据线。","\n\nKeep the camera on and connected until completion.");
            ok = enable ? T("确认启用","Enable") : T("确认恢复","Restore");
        }
        Get<TextBlock>("DialogTitle").Text = title;
        Get<TextBlock>("DialogBody").Text = body;
        B("Confirm").Content = ok;
        B("Cancel").Content = mode=="help" ? T("USB 帮助","USB help") : mode=="usb" ? T("图文教程","Full guide") : mode=="demo" ? T("返回","Back") : T("取消","Cancel");
        Get<Grid>("Screen").IsEnabled = false;
        Get<Grid>("Shade").Visibility = Visibility.Visible;
        B(edit ? "Cancel" : "Confirm").Focus();
    }

    void Dismiss()
    {
        Get<Grid>("Shade").Visibility = Visibility.Collapsed;
        Get<Grid>("Screen").IsEnabled = true;
        dialog = "";
    }

    static string ReadResult(string folder,string action)
    {
        var start = new ProcessStartInfo(FilePath.Combine(folder, @"runtime\python.exe"), "-B -X utf8 desktop.py " + action);
        start.WorkingDirectory = folder;
        start.CreateNoWindow = true;
        start.UseShellExecute = false;
        start.RedirectStandardOutput = start.RedirectStandardError = true;
        using (var child = Process.Start(start)) {
            var err = child.StandardError.ReadToEndAsync();
            string line = child.StandardOutput.ReadToEnd().Trim();
            child.WaitForExit();
            err.Wait();
            if (child.ExitCode != 0 || !line.StartsWith("RX1/")) return "files";
            return line.Substring(4);
        }
    }
    async Task Start(string action)
    {
        if (busy) return;
        busy = true;
        state = action;
        Paint();
        try { state = await Task.Run(() => ReadResult(root,action)); }
        catch(Exception) { state = "files"; }
        finally { busy = false; Paint(); }
    }

    internal Window Create(bool smoke)
    {
        var win = new Window { Title="RX1 Extras", Width=886, Height=624, MinWidth=605, MinHeight=435,
            MaxWidth=1350, MaxHeight=945, WindowStartupLocation=WindowStartupLocation.CenterScreen,
            Background=Ink("#F4F5F6"),Content=new Viewbox { Child=page, Stretch=Stretch.Uniform } };
        win.Width = Math.Min(win.Width,SystemParameters.WorkArea.Width);
        win.Height = Math.Min(win.Height,SystemParameters.WorkArea.Height);
        if (smoke) { win.Opacity = 0; win.ShowInTaskbar = false; win.ShowActivated = false; }
        win.Loaded += async delegate {
            await Start("probe");
            if (smoke) Application.Current.Shutdown(Messages.ContainsKey(state) && state!="files" && state!="failed" ? 0:1);
        };
        win.Closing += (sender,args) => { if (busy) args.Cancel=true; };
        win.PreviewKeyDown += (sender,args) => { if (args.Key==Key.Escape && dialog!="") { Dismiss(); args.Handled=true; } };
        return win;
    }

    static readonly Dictionary<string,string[]> Messages = new Dictionary<string,string[]> {
        {"probe",new[]{"正在检查连接","Checking USB","正在检查电脑的 USB 环境和相机连接。","Checking the USB library and connected devices."}},
        {"absent",new[]{"等待连接相机","Connect your RX1","打开相机，将「USB 连接」设为「海量存储器」。用数据线连接电脑，再点击「检测相机」。","Turn on the camera, set USB Connection to Mass Storage and connect it with a data cable. Then choose Detect camera."}},
        {"connected",new[]{"发现 RX1","RX1 connected","点击「检测相机」核对固件和背盘状态。检测时 USB 会短暂重新连接。","Choose Detect camera to check the firmware and wheel. USB will briefly reconnect."}},
        {"status",new[]{"正在检测相机","Checking the camera","正在核对机型、固件和背盘状态。请保持相机开机和连接。","Checking the model, firmware and wheel. Keep the camera on and connected."}},
        {"apply",new[]{"正在启用背盘 ISO","Enabling rear-wheel ISO","正在保存恢复记录并核对设置。请保持连接，等待完成提示。","Saving the recovery record and verifying settings. Keep the cable connected."}},
        {"restore",new[]{"正在恢复原厂背盘","Restoring the wheel","正在恢复背盘分配和 ISO 顺序。请保持连接，等待完成提示。","Restoring the wheel and ISO order. Keep the cable connected."}},
        {"original",new[]{"原厂背盘 · 可以启用","Original wheel · Ready","相机检测通过。点击「启用背盘 ISO」，让机背 DISP 圆盘直接控制固定 ISO。","Camera verified. Choose Enable wheel ISO to adjust fixed ISO directly with the rear DISP wheel."}},
        {"restored",new[]{"已恢复原厂背盘","Original wheel restored","恢复完成，当前 ISO 值和配色保留。等读写灯熄灭后安全弹出相机。","Your ISO value and colors are unchanged. Wait for the access lamp to go out, then safely eject."}},
        {"active",new[]{"背盘 ISO 已启用","Rear-wheel ISO enabled","等读写灯熄灭后安全弹出相机。选 A 档和 ISO 400，退出菜单，转动机背 DISP 圆盘试拍。","Wait for the access lamp to go out, then safely eject. Select A and ISO 400, exit the menu and turn the rear wheel."}},
        {"active_alone",new[]{"已启用 · 恢复记录在其他位置","Enabled · Recovery record unavailable","可正常试拍。需要恢复时，请在原电脑和原 Windows 账户下检测，使用启用时保存的记录。","You can use the wheel. To restore, use the original PC and Windows account with its recovery record."}},
        {"incomplete",new[]{"上次操作未完成","Interrupted change","已找到本机恢复记录。确认连接的是原机，选择「恢复原厂背盘」，再重新检测。","Recovery record found. Verify the same body is connected, choose Restore wheel, then detect again."}},
        {"record",new[]{"请检查恢复记录","Check the recovery record","请在启用功能时的电脑和 Windows 账户下重试。保留 pending.json，按使用指南中的恢复步骤处理。","Use the same PC and Windows account as before. Keep pending.json and follow the recovery guide."}},
        {"model",new[]{"请核对背盘功能的适用机型","Check wheel compatibility","背盘功能适用于 DSC-RX1、固件 1.00、产品代码 0080812110。产品代码 0080812147 可切换到「备份与解包」。","Wheel control requires DSC-RX1 1.00, code 0080812110. For 0080812147, use Backup & Extract."}},
        {"library",new[]{"电脑缺少 USB 运行库","USB library missing","点「使用指南 → USB 帮助」准备 64 位 libusb。完成后重新打开程序，点击「检测相机」。","Follow the USB steps in docs/use.en.md to set up 64-bit libusb. Reopen the app and choose Detect camera."}},
        {"driver",new[]{"请检查 USB 驱动","Check the USB driver","关闭其他相机软件，检查设备管理器中的 RX1 状态，再点击「检测相机」。详见「使用指南 → USB 帮助」。","Close other camera software. Check the RX1 in Device Manager and try again. See docs/use.en.md."}},
        {"mode",new[]{"请检查 USB 连接模式","Check USB mode","在相机设置中选择「USB 连接 → 海量存储器」，重新接线，再点击「检测相机」。","Set USB Connection to Mass Storage in Setup. Reconnect the cable and choose Detect camera."}},
        {"multiple",new[]{"请只连接一台 RX1","Connect one RX1","暂时断开其他索尼 USB 设备，再点击「检测相机」。","Disconnect other Sony USB devices and choose Detect camera again."}},
        {"locked",new[]{"程序或文件正在使用","File or camera busy","请关闭其他 RX1 工具，使用原 Windows 账户重试。","Close other RX1 tools and try again from the original Windows account."}},
        {"files",new[]{"请重新解压便携包","Extract the full package","请右键 ZIP 选择「全部解压」，从完整的 RX1 文件夹启动 RX1.exe。","Choose Extract All on the ZIP and launch RX1.exe inside the complete RX1 folder."}},
        {"windows",new[]{"Windows 设备检查未完成","Windows device check failed","在设备管理器中确认可以看到 RX1，再点击「检测相机」。","Check that the RX1 appears in Device Manager, then choose Detect camera again."}},
        {"timeout",new[]{"连接超时","Connection timed out","等待相机恢复海量存储器，再重新检测。若提示上次操作未完成，请使用原电脑恢复背盘。","Wait for Mass Storage mode and detect again. For an interrupted change, restore on the original PC."}},
        {"disabled",new[]{"请核对背盘设置","Check wheel settings","请退出相机菜单，检查背盘分配后重新检测。","Exit the camera menu, check the control wheel assignment and try again."}},
        {"settings",new[]{"相机设置需要确认","Check camera settings","请切换到 A 档并退出菜单，核对背盘分配后重新检测。","Switch to A, close the menu and check the wheel assignment before detecting again."}},
        {"layout",new[]{"检测到不同的背盘配置","Unexpected wheel configuration","请保留恢复记录，核对机型和固件。若曾用其他工具改过背盘，请先核实原来的设置。","Keep the recovery record. Check the model, firmware and any earlier changes to the wheel."}},
        {"failed",new[]{"操作未确认","Operation not confirmed","保持连接，等相机回到海量存储器后再检测。若上次操作未完成，请选择「恢复原厂背盘」。","Keep the cable connected. When Mass Storage returns, detect again. If interrupted, choose Restore wheel."}}
    };
}
