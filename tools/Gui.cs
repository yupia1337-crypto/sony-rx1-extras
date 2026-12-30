using System;
using System.Windows;

class Gui
{
    [STAThread]
    static int Main(string[] args)
    {
        bool smoke = args.Length == 1 && args[0] == "--verify-ui";
        if (!smoke && args.Length > 0) return Launcher.Command(args);
        try {
            var app = new Application();
            return app.Run(new Desktop().Create(smoke));
        } catch (Exception e) {
            if (smoke) return 1;
            MessageBox.Show("请将 ZIP 全部解压后，从 RX1 文件夹启动。\nExtract the entire ZIP and run RX1.exe inside RX1.\n\n" +
                e.GetBaseException().Message, "RX1 Extras", MessageBoxButton.OK, MessageBoxImage.Error);
            return 1;
        }
    }
}
