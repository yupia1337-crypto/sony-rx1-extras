using System;
using System.Diagnostics;
using System.IO;
using System.Linq;
using System.Text;
using System.Threading.Tasks;
using System.Web.Script.Serialization;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Media;
using System.Windows.Shapes;
using FilePath = System.IO.Path;

internal partial class Desktop
{
    public class FileRow
    {
        public string name { get; set; }
        public string status { get; set; }
        public string zh { get; set; }
        public string en { get; set; }
    }
    public class Job
    {
        public string stage { get; set; }
        public string folder { get; set; }
        public string code { get; set; }
        public string kind { get; set; }
        public long done { get; set; }
        public long size { get; set; }
        public int total { get; set; }
        public FileRow[] rows { get; set; }
    }

    bool archive;
    Job job = new Job { stage="idle" };
    string outputDir;
    const long MiB = 1048576;
    string OutputRoot { get { return FilePath.Combine(FilePath.GetDirectoryName(pref), "research-output"); } }

    void InitArchive()
    {
        B("WheelTab").Click += delegate { if (!busy) { archive=false; Paint(); } };
        B("ArchiveTab").Click += delegate { if (!busy) { archive=true; Paint(); } };
        B("BackUp").Click += delegate { Show("backup"); };
        B("ImageFile").Click += async delegate {
            var file = new Microsoft.Win32.OpenFileDialog {
                Title=T("打开应用分区镜像或压缩包","Open an application image or archive"),
                Filter=T("镜像与压缩包","Images and archives")+"|*.img;*.bin;*.tpzl;*.ext2;*.zip;*.tar;*.gz;*.xz;*.bz2;*.tgz|"+T("全部文件","All files")+"|*.*"
            };
            if (file.ShowDialog()==true) await RunArchive("extract",file.FileName);
        };
        B("InputFolder").Click += async delegate {
            using (var pick = new System.Windows.Forms.FolderBrowserDialog()) {
                pick.Description=T("选择已经解开的文件系统目录","Choose the extracted filesystem folder");
                pick.ShowNewFolderButton=false;
                if (pick.ShowDialog()==System.Windows.Forms.DialogResult.OK)
                    await RunArchive("extract",pick.SelectedPath);
            }
        };
        B("Results").Click += delegate {
            try {
                var path = outputDir ?? OutputRoot;
                Directory.CreateDirectory(path);
                Process.Start(new ProcessStartInfo(path) { UseShellExecute=true });
            } catch (Exception) {
                Get<TextBlock>("JobHint").Text=T("请在资源管理器打开 ","Open in File Explorer  ")+(outputDir ?? OutputRoot);
            }
        };
    }

    string Explain(string code)
    {
        switch (code) {
            case "model": return T("需要初代 DSC-RX1、固件 1.00，产品代码 0080812110 或 0080812147。","Use a DSC-RX1 with firmware 1.00 and product code 0080812110 or 0080812147.");
            case "library": return T("缺少 USB 运行库，请看「使用指南 → USB 帮助」。也可以打开已有镜像。","USB library missing. See Quick guide → USB help. You can still open an existing image.");
            case "absent": case "mode": return T("将 USB 连接设为「海量存储器」，用数据线连接一台开机的 RX1 后重试。","Select Mass Storage, turn on one RX1 and connect it with a data cable.");
            case "multiple": return T("请只连接一台索尼相机，再重新备份。","Connect only one Sony camera, then retry.");
            case "driver": case "windows": return T("请关闭照片导入程序，检查 USB 驱动。详见「使用指南 → USB 帮助」。","Close photo import apps and check your USB driver. See Quick guide → USB help.");
            case "locked": return T("请关闭其他 RX1 工具，确认当前账户可以保存文件。","Close other RX1 tools and check that your account can save files.");
            case "saved_error": return T("原始镜像已保留。打开结果文件夹查看 application.img，核对格式和磁盘空间。","The image was saved. Open the results folder for application.img. Check its format and disk space.");
            case "interrupted": return T("传输未完成。确认相机恢复海量存储器后再试。请勿使用 .part 文件。","Transfer incomplete. Wait for Mass Storage before retrying. Leave the .part file unused.");
            case "space": return T("请在系统盘腾出至少 336 MiB 后重试。","Free at least 336 MiB on the system drive and retry.");
            case "missing_input": return T("找不到输入，请重新选择原始镜像或文件夹。","Input not found. Select the original image or folder again.");
            case "format": return T("无法解包。请选择完整的 TPZL、ext2、ZIP 或 TAR 文件。","Select a complete TPZL, ext2, ZIP or TAR file.");
            case "file_io": return T("请核对文件访问权限和剩余磁盘空间。","Check file permissions and free disk space.");
            case "files": return T("请将下载的 ZIP 全部解压后重新打开 RX1.exe。","Extract the entire ZIP, then reopen RX1.exe.");
            default: return T("检查 USB 连接和磁盘空间。相机恢复海量存储器后再重试。","Check USB and free disk space. Retry after the camera returns to Mass Storage.");
        }
    }

    void PaintArchive()
    {
        B("WheelTab").Content=T("背盘 ISO","Wheel ISO");
        B("ArchiveTab").Content=T("备份与解包","Backup & Extract");
        B("WheelTab").Background=Ink(archive ? "#E4E8EC":"#FFFFFF");
        B("ArchiveTab").Background=Ink(archive ? "#FFFFFF":"#E4E8EC");
        B("WheelTab").IsEnabled=B("ArchiveTab").IsEnabled=!busy;
        Get<Grid>("WheelView").Visibility=archive ? Visibility.Collapsed:Visibility.Visible;
        Get<Grid>("ArchiveView").Visibility=archive ? Visibility.Visible:Visibility.Collapsed;
        if (!archive) return;
        Get<TextBlock>("ArchiveHeading").Text=T("应用分区备份","Application backup");
        Get<TextBlock>("ArchiveIntro").Text=T("从相机只读备份并自动解包，或从电脑打开已有镜像、压缩包及目录。","Read the camera and extract files, or open a local image, archive or folder.");
        B("BackUp").Content=T("备份并解包","Back up & extract");
        B("ImageFile").Content=T("打开镜像","Open image");
        B("InputFolder").Content=T("打开文件夹","Open folder");
        B("Results").Content=T("查看结果文件夹","Show results");
        foreach (var id in new[]{"BackUp","ImageFile","InputFolder","Results"}) B(id).IsEnabled=!busy;
        string title=T("选择备份来源","Choose a source");
        string hint=T("连接相机前请将 USB 设为海量存储器。已有文件可直接打开，无需连接相机。","Use Mass Storage for a connected camera. To work offline, open a file or folder.");
        string label=T("相机备份   →   自动解包   →   文件清单","Camera backup   →   Extraction   →   File list");
        string text=T("相机备份会保存原始镜像和提取的文件。离线支持 TPZL、ext2、ZIP、TAR 及已解开的文件夹。\n每次操作单独保存，点击「查看结果文件夹」可打开保存位置。","Camera backups include the original image. Open TPZL, ext2, ZIP, TAR or an extracted folder offline. Each run gets its own folder. Choose Show results to find your files.");
        string color="#738191";
        bool result=job.stage=="result";
        bool pending=!result && job.stage!="idle" && job.stage!="error";
        var bar=Get<ProgressBar>("JobBar");
        bar.Visibility=pending ? Visibility.Visible : Visibility.Collapsed;
        bar.IsIndeterminate=pending && job.stage!="decode";
        if (pending) {
            color="#3979C9";
            bool device=job.stage=="connect" || job.stage=="read";
            hint=device ? T("请保持相机开机和数据线连接，等待读取完成。","Keep the camera on and connected until the transfer finishes.") :
                T("正在电脑上提取研究文件。完成后可查看清单。","Extracting research files locally. The file list will appear here.");
            text=device ? T("工具只读取应用分区，照片请另行导入。","Only the application partition is read. Import photos separately.") :
                T("每次提取都会创建单独的结果目录。","Each extraction uses a separate output folder.");
            title=device ? T("正在备份","Backing up") : T("正在解包","Extracting files");
            label=T("正在扫描文件","Scanning files");
            if (job.stage=="connect") label=T("正在核对相机和固件","Checking camera and firmware");
            if (job.stage=="read") label=T("已读取  ","Received  ")+(job.done/(double)MiB).ToString("0.0")+" MiB";
            if (job.stage=="saved") label=T("原始镜像已保存","Original image saved");
            if (job.stage=="decode") {
                bar.Value=100.0*job.done/job.total;
                label="TPZL    "+job.done+" / "+job.total+"    "+(int)bar.Value+"%";
            }
        } else if (job.stage=="error") {
            color="#D46C28";
            title=job.code=="saved_error" ? T("已保存镜像，解包未完成","Image saved, extraction incomplete") : T("操作未完成","Operation incomplete");
            hint=Explain(job.code);
            label=T("下一步","Next step");
            text=T("如已有 application.img，可直接选择「打开镜像」重试解包。连接问题请查看使用指南。","If you have application.img, use Open image to retry offline. See Quick guide for USB help.");
        } else if (result) {
            int count=job.rows.Count(f=>f.status=="ok");
            bool warning=job.size!=0 && job.size!=95*MiB;
            color=count==0 || warning ? "#D46C28" : "#16966A";
            title=(job.size>0 ? T("备份已保存","Backup saved") : T("解包完成","Extraction complete"))+"   ·   "+count+"/"+job.rows.Length+
                "   ·   "+job.kind.ToUpperInvariant()+(job.size>0 ? "   "+(job.size/(double)MiB).ToString("0.##")+" MiB":"");
            hint=warning ? T("镜像长度与 95 MiB 参考值不同，请查看 summary.txt 并核对来源。","Image size differs from the 95 MiB reference. Check summary.txt and the source.") :
                count==0 ? T("未提取到目标文件。请查看列表，并核对所选输入。","No matching files extracted. Review the list and check your input.") :
                count==16 && job.rows.Any(f=>f.name=="key_config.bin" && f.status=="missing") ?
                T("已提取全部 16 个库。此输入未找到 key_config.bin，详情见 report.json。","All 16 libraries extracted. This input lacks key_config.bin. See report.json.") :
                T("下方列出 17 项文件及用途。打开结果文件夹查看文件和 report.json。","Scroll for all 17 items and their uses. Show results opens the files and report.json.");
            DrawRows();
        }
        Get<Ellipse>("JobLight").Fill=Ink(color);
        Get<TextBlock>("JobTitle").Text=title;
        Get<TextBlock>("JobHint").Text=hint;
        Get<TextBlock>("ProcessTitle").Text=label;
        Get<TextBlock>("ProcessBody").Text=text;
        Get<Grid>("JobEmpty").Visibility=result ? Visibility.Collapsed:Visibility.Visible;
        Get<ScrollViewer>("RowsScroll").Visibility=result ? Visibility.Visible:Visibility.Collapsed;
    }

    void DrawRows()
    {
        var panel=Get<StackPanel>("FileRows");
        panel.Children.Clear();
        foreach (var item in job.rows.OrderBy(f=>f.status=="ok")) {
            bool ok=item.status=="ok";
            var row=new StackPanel { Orientation=Orientation.Horizontal, Height=30,
                Background=Ink(panel.Children.Count%2==0 ? "#F3F6F8":"#FFFFFF") };
            string status=ok ? T("已提取","Extracted") : item.status=="missing" ? T("未找到","Missing") :
                item.status=="duplicate" ? T("同名冲突","Duplicate") : T("格式或大小异常","Invalid");
            row.Children.Add(new TextBlock { Text=status, FontSize=13, Width=110, Padding=new Thickness(10,0,0,0),
                Foreground=Ink(ok ? "#147451":"#A04B0E"), VerticalAlignment=VerticalAlignment.Center });
            row.Children.Add(new TextBlock { Text=item.name, FontFamily=new FontFamily("Consolas"), FontSize=13,
                Width=217, VerticalAlignment=VerticalAlignment.Center });
            string use=T(item.zh,item.en);
            row.Children.Add(new TextBlock { Text=use, ToolTip=use, FontSize=13, Width=397, TextTrimming=TextTrimming.CharacterEllipsis,
                Foreground=Ink("#485561"), VerticalAlignment=VerticalAlignment.Center });
            panel.Children.Add(row);
        }
    }

    static void ArchiveProcess(string folder,string action,string path,Action<Job> update)
    {
        if (action!="backup" && action!="extract") throw new ArgumentException("action");
        var info=new ProcessStartInfo(FilePath.Combine(folder,@"runtime\python.exe"),"-B -X utf8 desktop.py "+action) {
            WorkingDirectory=folder, CreateNoWindow=true, UseShellExecute=false,
            RedirectStandardOutput=true, RedirectStandardError=true, StandardOutputEncoding=Encoding.UTF8 };
        if (path!=null) info.EnvironmentVariables["RX1_EXTRACT_PATH"]=path;
        using (var child=Process.Start(info)) {
            var err=child.StandardError.ReadToEndAsync();
            var json=new JavaScriptSerializer();
            bool finished=false;
            string line;
            while ((line=child.StandardOutput.ReadLine())!=null) {
                if (!line.StartsWith("{")) continue;
                var item=json.Deserialize<Job>(line);
                finished=item.stage=="result" || item.stage=="error";
                update(item);
            }
            child.WaitForExit();
            err.Wait();
            if (!finished) throw new InvalidDataException();
        }
    }

    async Task RunArchive(string action,string input)
    {
        if (busy) return;
        busy=true;
        outputDir=null;
        job=new Job {stage=action=="backup" ? "connect":"scan"};
        Get<ScrollViewer>("RowsScroll").ScrollToTop();
        Paint();
        try {
            await Task.Run(()=>ArchiveProcess(root,action,input,item=>page.Dispatcher.Invoke(new Action(()=>{
                if (!String.IsNullOrEmpty(item.folder)) outputDir=item.folder;
                job=item;
                PaintArchive();
            }))));
        } catch(Exception) { job=new Job {stage="error",code="files"}; }
        finally {
            busy=false;
            if (action=="backup") state=job.stage=="result" ? "connected" : "absent";
            Paint();
        }
    }
}
