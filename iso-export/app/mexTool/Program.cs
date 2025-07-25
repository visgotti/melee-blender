using System;
using System.IO;
using System.Threading;
using System.Windows.Forms;
using mexTool.Core;

namespace mexTool
{
    static class Program
    {        /// <summary>
        /// The main entry point for the application.
        /// </summary>
        [STAThread]
        static void Main(string[] args)
        {
            // Redirect console output to a log file for CLI mode
            if (args.Length > 0 && (args[0] == "--version" || args[0] == "--export-iso"))
            {
                string logPath = Path.Combine(Path.GetTempPath(), "mexTool_cli.log");
                using (StreamWriter writer = new StreamWriter(logPath, true))
                {
                    Console.SetOut(writer);
                    Console.WriteLine($"Command line arguments: {string.Join(" ", args)}");
                    Console.WriteLine($"Started at: {DateTime.Now}");
                }
            }

            // Check for CLI mode - version info
            if (args.Length > 0 && args[0] == "--version")
            {
                using (StreamWriter writer = new StreamWriter(Path.Combine(Path.GetTempPath(), "mexTool_cli.log"), true))
                {
                    Console.SetOut(writer);
                    Console.WriteLine($"mexTool CLI v1.0");
                    Console.WriteLine($"Built with command line ISO export capability");
                }
                return;
            }
              // Check for CLI mode - extract ISO to file system
            if (args.Length >= 2 && args[0] == "--export-iso")
            {
                string isoPath = args[1];
                string exportDir = args.Length >= 3 ? args[2] : Path.Combine(Path.GetDirectoryName(isoPath), "exported");
                
                // Create a direct file to indicate we started
                File.WriteAllText(Path.Combine(Path.GetTempPath(), "mexTool_cli_started.txt"), 
                    $"Started at: {DateTime.Now}\nISO: {isoPath}\nExport: {exportDir}");
                
                string logPath = Path.Combine(Path.GetTempPath(), "mexTool_cli.log");
                using (StreamWriter writer = new StreamWriter(logPath, true))
                {
                    Console.SetOut(writer);
                    Console.WriteLine($"================ NEW EXPORT RUN ================");
                    Console.WriteLine($"Started at: {DateTime.Now}");
                    Console.WriteLine($"Opening ISO: {isoPath}");
                    Console.WriteLine($"Exporting to: {exportDir}");
                    Console.WriteLine($"Writing log to: {logPath}");
                    
                    ExportIsoAsFileSystem(isoPath, exportDir);
                    
                    Console.WriteLine($"Export process completed at: {DateTime.Now}");
                    Console.WriteLine($"================ END EXPORT RUN ================");
                }
                
                // Create a direct file to indicate completion
                File.WriteAllText(Path.Combine(Path.GetTempPath(), "mexTool_cli_completed.txt"), 
                    $"Completed at: {DateTime.Now}\nISO: {isoPath}\nExport: {exportDir}");
                    
                return;
            }

            bool enableDpi = false;

            foreach (var v in args)
            {
                if (v == "-dpi")
                    enableDpi = true;
            }

            if (enableDpi && Environment.OSVersion.Version.Major >= 6)
                SetProcessDPIAware();

            Application.EnableVisualStyles();
            Application.SetCompatibleTextRenderingDefault(false);
            Thread.CurrentThread.CurrentCulture = System.Globalization.CultureInfo.InvariantCulture;
            ApplicationSettings.Init();
            Application.Run(new MxDtWindow());
        }        [System.Runtime.InteropServices.DllImport("user32.dll")]
        private static extern bool SetProcessDPIAware();        static void ExportIsoAsFileSystem(string isoPath, string exportDir)
        {
            try
            {
                Console.WriteLine($"DEBUG: Starting export process");
                Console.WriteLine($"DEBUG: Current directory: {Directory.GetCurrentDirectory()}");
                
                if (!File.Exists(isoPath))
                {
                    Console.WriteLine($"Error: ISO file not found at {isoPath}");
                    return;
                }

                // Get file info for debugging
                var isoFileInfo = new FileInfo(isoPath);
                Console.WriteLine($"DEBUG: ISO file size: {isoFileInfo.Length / (1024 * 1024)} MB");
                Console.WriteLine($"DEBUG: ISO last modified: {isoFileInfo.LastWriteTime}");

                // Ensure export directory exists
                Directory.CreateDirectory(exportDir);
                
                Console.WriteLine($"ISO Path is valid: {File.Exists(isoPath)}");
                Console.WriteLine($"ISO Path: {isoPath}");
                Console.WriteLine($"Export Directory: {exportDir}");

                // Skip MEX initialization and use FS_ISO directly for CLI export
                Console.WriteLine("DEBUG: Using direct FS_ISO for export (bypassing MEX)...");
                var fs_iso = new Core.FileSystem.FS_ISO();
                
                if (!fs_iso.TryOpen(isoPath))
                {
                    Console.WriteLine("Failed to open ISO. Make sure it's a valid GameCube ISO file.");
                    return;
                }

                Console.WriteLine("Successfully opened ISO.");

                try 
                {
                    // Create a root file to verify export is starting
                    try
                    {
                        File.WriteAllText(Path.Combine(exportDir, "export_started.txt"), $"Export started at {DateTime.Now}");
                        Console.WriteLine("DEBUG: Created export_started.txt marker file");
                    }
                    catch (Exception ex)
                    {
                        Console.WriteLine($"WARNING: Could not create marker file: {ex.Message}");
                    }

                    Console.WriteLine("Getting file list...");
                    string[] files = null;
                    
                    try
                    {
                        files = fs_iso.GetFileList();
                        Console.WriteLine($"DEBUG: GetFileList() returned successfully");
                    }
                    catch (Exception ex)
                    {
                        Console.WriteLine($"ERROR in GetFileList: {ex.Message}");
                        Console.WriteLine(ex.StackTrace);
                        return;
                    }
                    
                    Console.WriteLine($"Found {files?.Length ?? 0} files to export");

                    if (files == null || files.Length == 0)
                    {
                        Console.WriteLine("No files found to export. The ISO may be corrupted or in an unsupported format.");
                        return;
                    }

                    // Log first 10 files for debugging
                    Console.WriteLine("DEBUG: First 10 files:");
                    for (int i = 0; i < Math.Min(10, files.Length); i++)
                    {
                        Console.WriteLine($"DEBUG: File {i}: {files[i]}");
                    }

                    int count = 0;
                    foreach (var file in files)
                    {
                        try
                        {
                            var outPath = Path.Combine(exportDir, file);
                            Directory.CreateDirectory(Path.GetDirectoryName(outPath));
                            
                            Console.WriteLine($"DEBUG: Exporting file: {file}");
                            // Use the DumpFileFromISO method directly from FS_ISO
                            fs_iso.DumpFileFromISO(file, outPath);
                            
                            count++;
                            if (count % 10 == 0 || count == files.Length)
                            {
                                Console.WriteLine($"Exported {count}/{files.Length} files");
                            }
                        }
                        catch (Exception ex)
                        {
                            Console.WriteLine($"Error exporting file {file}: {ex.Message}");
                        }
                    }

                    // Create a file to verify export completed
                    File.WriteAllText(Path.Combine(exportDir, "export_completed.txt"), $"Export completed at {DateTime.Now}\nExported {count} files");

                    Console.WriteLine("Export complete.");
                }
                finally
                {
                    Console.WriteLine("Closing filesystem...");
                    fs_iso.Close();
                }
            }
            catch (Exception ex)
            {
                Console.WriteLine($"Error during export: {ex.Message}");
                Console.WriteLine(ex.StackTrace);
            }
        }
    }
}
