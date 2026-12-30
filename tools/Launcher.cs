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
            Console.Error.WriteLine("RX1-cli.exe check | demo | status | apply | restore");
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

    internal static int Command(string[] args)
    {
        if (args.Length != 1) return Run("help");
        return Run(args[0]);
    }
    static int Main(string[] args)
    {
        Console.OutputEncoding = new UTF8Encoding(false);
        return Command(args);
    }
}
