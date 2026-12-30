using System;
using System.Diagnostics;
using System.IO;
using System.Text;

class Launcher
{
    static readonly string Root = AppDomain.CurrentDomain.BaseDirectory;

    static int Run(string command)
    {
        if (command != "check" && command != "demo" && command != "status"
            && command != "apply" && command != "restore")
        {
            Console.Error.WriteLine("RX1.exe check | demo | status | apply | restore");
            return 2;
        }
        var info = new ProcessStartInfo(Path.Combine(Root, @"runtime\python.exe"),
            "-B -X utf8 launch.py " + command);
        info.WorkingDirectory = Root;
        info.UseShellExecute = false;
        using (var proc = Process.Start(info))
        {
            proc.WaitForExit();
            return proc.ExitCode;
        }
    }

    static int Main(string[] args)
    {
        Console.OutputEncoding = new UTF8Encoding(false);
        if (args.Length > 1) return Run("help");
        if (args.Length == 1) return Run(args[0]);
        Console.WriteLine("Sony RX1 Extras  " + File.ReadAllText(Path.Combine(Root, "VERSION")).Trim());
        Console.WriteLine("DSC-RX1  1.00  /  0080812110");
        Console.WriteLine("1  模拟背盘调节       Offline demo");
        Console.WriteLine("2  检查运行环境       Check installation");
        Console.WriteLine("3  查看相机状态       Camera status");
        Console.WriteLine("4  启用背盘 ISO       Apply (Original only)");
        Console.WriteLine("5  恢复原厂背盘       Restore");
        Console.WriteLine("0  退出               Exit");
        Console.Write("选择 / Select > ");
        string choice = Console.ReadLine();
        if (choice == null || choice == "0") return 0;
        int index;
        if (!int.TryParse(choice, out index) || index < 1 || index > 5) return 2;
        if (index >= 3)
        {
            Console.WriteLine("请只连接一台 RX1，大容量存储模式。操作中保持连接。");
            Console.WriteLine("Connect one RX1 in Mass Storage mode. Keep it connected.");
            if (index == 4) Console.WriteLine("先确认状态为 Original。Check for Original before applying.");
            Console.Write("输入 YES 继续 / Type YES to continue > ");
            if (Console.ReadLine() != "YES") return 0;
        }
        int result = Run(new string[] {"demo", "check", "status", "apply", "restore"}[index - 1]);
        Console.WriteLine("按回车退出 / Press Enter to exit");
        Console.ReadLine();
        return result;
    }
}
