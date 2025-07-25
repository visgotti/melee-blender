using System.IO;
using HSDRaw;
using HSDRaw.Common;
using HSDRaw.Tools;
using HSDRawViewer.Converters;
using HSDRawViewer.Rendering;
using HSDRawViewer.Tools;
using HSDRawViewer.Tools.Animation;

namespace HSDCliExporter
{
    class Program
    {
        static void Main(string[] args)
        {
            if (args.Length < 2)
            {
                System.Console.WriteLine("Usage: HSDCliExporter <input.dat> <output_basename>");
                return;
            }

            string inputPath = args[0];
            string outputBasename = args[1];

            if (!File.Exists(inputPath))
            {
                System.Console.WriteLine($"Error: Input file not found at {inputPath}");
                return;
            }

            HSDRawFile file = new HSDRawFile(inputPath);

            // Print out all available roots for debugging
            Console.WriteLine("Available roots in the file:");
            foreach (var r in file.Roots)
            {
                Console.WriteLine($"  - {r.Name} ({r.Data?.GetType().Name ?? "null"})");
            }

            // Find the first JOBJ root (likely to be the character's joint/skeleton)
            HSD_JOBJ root = null;
            foreach (var r in file.Roots)
            {
                if (r.Data is HSD_JOBJ jobj)
                {
                    Console.WriteLine($"Using root: {r.Name}");
                    root = jobj;
                    break;
                }
            }

            if (root == null)
            {
                Console.WriteLine("No JOBJ root found in the file. Cannot export model.");
                return;
            }

            // Create output directory if it doesn't exist
            string outputDir = Path.GetDirectoryName(outputBasename);
            if (!string.IsNullOrEmpty(outputDir) && !Directory.Exists(outputDir))
            {
                Console.WriteLine($"Creating output directory: {outputDir}");
                Directory.CreateDirectory(outputDir);
            }
            
            var jointMap = new JointMap();

            // Export to DAE
            var daePath = outputBasename + ".dae";
            Console.WriteLine($"Exporting to {daePath}...");
            var settings = new ModelExportSettings();
            ModelExporter.ExportFile(daePath, root, settings, jointMap);

            // Export to SMD
            var smdPath = outputBasename + ".smd";
            Console.WriteLine($"Exporting to {smdPath}...");
            ModelExporter.ExportFile(smdPath, root, settings, jointMap);

            Console.WriteLine("Export complete.");
        }
    }
}
