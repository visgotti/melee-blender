using HSDRaw;
using HSDRaw.Common.Animation;
using HSDRaw.Tools.Melee;
using System;
using System.IO;
using System.Text.Json;

namespace HSDCliAnimExporter
{
    internal class Program
    {
        static void Main(string[] args)
        {
            // Show usage if no arguments provided
            if (args.Length < 2)
            {
                ShowUsage();
                return;
            }

            // Parse additional options
            bool exportJson = Array.Exists(args, arg => arg.ToLower() == "--json");
            bool exportAnim = Array.Exists(args, arg => arg.ToLower() == "--anim") || true; // Export .anim by default
            bool verbose = Array.Exists(args, arg => arg.ToLower() == "--verbose");

            // Parse named parameters
            string baseFile = null;
            string ajFile = null;
            string inputFile = null;
            string outputDir = null;

            for (int i = 0; i < args.Length; i++)
            {
                if (args[i].Equals("-baseFile", StringComparison.OrdinalIgnoreCase) && i + 1 < args.Length)
                {
                    baseFile = args[++i];
                }
                else if (args[i].Equals("-ajFile", StringComparison.OrdinalIgnoreCase) && i + 1 < args.Length)
                {
                    ajFile = args[++i];
                }
                else if (args[i].Equals("-inputFile", StringComparison.OrdinalIgnoreCase) && i + 1 < args.Length)
                {
                    inputFile = args[++i];
                }
                else if (args[i].Equals("-outputDir", StringComparison.OrdinalIgnoreCase) && i + 1 < args.Length)
                {
                    outputDir = args[++i];
                }
            }

            try
            {
                // Check if we're in base+AJ mode
                if (baseFile != null && ajFile != null && outputDir != null)
                {
                    // Validate input files
                    if (!File.Exists(baseFile))
                    {
                        Console.WriteLine($"Error: Base file '{baseFile}' does not exist.");
                        return;
                    }

                    if (!File.Exists(ajFile))
                    {
                        Console.WriteLine($"Error: AJ file '{ajFile}' does not exist.");
                        return;
                    }

                    // Create output directory if it doesn't exist
                    Directory.CreateDirectory(outputDir);

                    // Process both files together
                    ProcessFighterAnimations(baseFile, ajFile, outputDir, exportJson, exportAnim, verbose);
                }
                // Check if we're in single file mode
                else if (inputFile != null && outputDir != null)
                {
                    // Validate input file
                    if (!File.Exists(inputFile))
                    {
                        Console.WriteLine($"Error: Input file '{inputFile}' does not exist.");
                        return;
                    }

                    // Create output directory if it doesn't exist
                    Directory.CreateDirectory(outputDir);

                    // Process the file based on its name/type
                    if (inputFile.Contains("AJ.dat", StringComparison.OrdinalIgnoreCase))
                    {
                        ProcessAJFile(inputFile, outputDir, exportJson, exportAnim, verbose);
                    }
                    else
                    {
                        ProcessBaseFile(inputFile, outputDir, exportJson, exportAnim, verbose);
                    }
                }
                // Fall back to positional arguments (legacy mode)
                else if (args.Length >= 3 && !args[2].StartsWith("--"))
                {
                    inputFile = args[0];
                    outputDir = args[1];

                    // Validate input file
                    if (!File.Exists(inputFile))
                    {
                        Console.WriteLine($"Error: Input file '{inputFile}' does not exist.");
                        return;
                    }

                    // Create output directory if it doesn't exist
                    Directory.CreateDirectory(outputDir);

                    // Process the file based on its name/type
                    if (inputFile.Contains("AJ.dat", StringComparison.OrdinalIgnoreCase))
                    {
                        ProcessAJFile(inputFile, outputDir, exportJson, exportAnim, verbose);
                    }
                    else
                    {
                        ProcessBaseFile(inputFile, outputDir, exportJson, exportAnim, verbose);
                    }
                }
                else
                {
                    Console.WriteLine("Error: Invalid combination of arguments.");
                    ShowUsage();
                }
            }
            catch (Exception ex)
            {
                Console.WriteLine($"Error: {ex.Message}");
                Console.WriteLine(ex.StackTrace);
            }
        }

        private static void ProcessAJFile(string inputFile, string outputDir, bool exportJson, bool exportAnim, bool verbose)
        {
            Console.WriteLine($"Processing AJ file: {inputFile}");

            // Load the AJ file data
            byte[] fileData = File.ReadAllBytes(inputFile);
            FighterAJManager ajManager = new FighterAJManager(fileData);

            // Get all animation symbols
            var symbols = ajManager.GetAnimationSymbols().ToArray();
            Console.WriteLine($"Found {symbols.Length} animations in the file.");

            // Process each animation
            int extractedCount = 0;
            foreach (string symbol in symbols)
            {
                try
                {
                    // Get animation data
                    byte[] animData = ajManager.GetAnimationData(symbol);
                    if (animData == null || animData.Length == 0)
                        continue;

                    // Create a valid filename from the symbol
                    string safeSymbol = MakeSafeFileName(symbol);
                    string outputFile = Path.Combine(outputDir, $"{safeSymbol}.dat");

                    // Save the animation to a file
                    File.WriteAllBytes(outputFile, animData);
                    
                    if (verbose)
                        Console.WriteLine($"Exported: {safeSymbol}");
                    
                    // Export as JSON if requested
                    if (exportJson)
                    {
                        try
                        {
                            ExportAnimationAsJson(animData, symbol, outputDir, verbose);
                        }
                        catch (Exception ex)
                        {
                            Console.WriteLine($"Warning: Failed to export JSON for '{symbol}': {ex.Message}");
                        }
                    }
                    
                    // Export as .anim if requested
                    if (exportAnim)
                    {
                        try
                        {
                            ExportAnimationAsAnim(animData, symbol, outputDir, verbose);
                        }
                        catch (Exception ex)
                        {
                            Console.WriteLine($"Warning: Failed to export .anim for '{symbol}': {ex.Message}");
                        }
                    }
                    
                    extractedCount++;
                }
                catch (Exception ex)
                {
                    Console.WriteLine($"Failed to export animation '{symbol}': {ex.Message}");
                }
            }

            Console.WriteLine($"Successfully exported {extractedCount} animations to {outputDir}");
        }

        private static void ProcessBaseFile(string inputFile, string outputDir, bool exportJson, bool exportAnim, bool verbose)
        {
            Console.WriteLine($"Processing base DAT file: {inputFile}");

            try
            {
                // Load the file
                HSDRawFile rawFile = new HSDRawFile(inputFile);
                
                if (rawFile.Roots.Count > 0)
                {
                    Console.WriteLine($"Found {rawFile.Roots.Count} root node(s) in the file.");
                    
                    // Export each root node
                    for (int i = 0; i < rawFile.Roots.Count; i++)
                    {
                        var root = rawFile.Roots[i];
                        string name = !string.IsNullOrEmpty(root.Name) ? root.Name : $"anim_{i}";
                        string safeFileName = MakeSafeFileName(name);
                        string outputFile = Path.Combine(outputDir, $"{safeFileName}.dat");

                        // Create a new file with just this root
                        HSDRawFile singleRoot = new HSDRawFile();
                        singleRoot.Roots.Add(root);
                        singleRoot.Save(outputFile);

                        if (verbose)
                            Console.WriteLine($"Exported: {safeFileName}");
                        
                        // Export as JSON if requested
                        if (exportJson)
                        {
                            try
                            {
                                using (MemoryStream ms = new MemoryStream())
                                {
                                    singleRoot.Save(ms);
                                    ExportAnimationAsJson(ms.ToArray(), name, outputDir, verbose);
                                }
                            }
                            catch (Exception ex)
                            {
                                Console.WriteLine($"Warning: Failed to export JSON for '{name}': {ex.Message}");
                            }
                        }
                        
                        // Export as .anim if requested
                        if (exportAnim)
                        {
                            try
                            {
                                using (MemoryStream ms = new MemoryStream())
                                {
                                    singleRoot.Save(ms);
                                    ExportAnimationAsAnim(ms.ToArray(), name, outputDir, verbose);
                                }
                            }
                            catch (Exception ex)
                            {
                                Console.WriteLine($"Warning: Failed to export .anim for '{name}': {ex.Message}");
                            }
                        }
                    }

                    Console.WriteLine($"Successfully exported {rawFile.Roots.Count} animations to {outputDir}");
                }
                else
                {
                    Console.WriteLine("No animations found in the file.");
                }
            }
            catch (Exception ex)
            {
                Console.WriteLine($"Error processing base file: {ex.Message}");
                throw;
            }
        }

        private static void ProcessFighterAnimations(string baseFile, string ajFile, string outputDir, bool exportJson, bool exportAnim, bool verbose)
        {
            Console.WriteLine($"Processing fighter animations:");
            Console.WriteLine($"  Base file: {baseFile}");
            Console.WriteLine($"  AJ file:   {ajFile}");
            Console.WriteLine($"  Output:    {outputDir}");

            try
            {
                // Load the base fighter file
                HSDRawFile baseRawFile = new HSDRawFile(baseFile);
                if (baseRawFile.Roots.Count == 0 || baseRawFile.Roots[0].Data == null)
                {
                    Console.WriteLine("Error: No valid data found in base fighter file.");
                    return;
                }

                // Check if the base file contains SBM_FighterData
                if (!(baseRawFile.Roots[0].Data is HSDRaw.Melee.Pl.SBM_FighterData fighterData))
                {
                    Console.WriteLine("Error: Base fighter file does not contain valid fighter data.");
                    return;
                }

                // Load the AJ file data
                byte[] ajFileData = File.ReadAllBytes(ajFile);
                FighterAJManager ajManager = new FighterAJManager(ajFileData);
                
                // Get animation table from fighter data
                var actionTable = fighterData.FighterActionTable.Commands;
                if (actionTable == null || actionTable.Length == 0)
                {
                    Console.WriteLine("Error: No action table found in fighter data.");
                    return;
                }

                int extractedCount = 0;
                
                // Extract animations based on the fighter's action table
                using (BinaryReader reader = new BinaryReader(new FileStream(ajFile, FileMode.Open, FileAccess.Read)))
                {
                    foreach (var action in actionTable)
                    {
                        if (action.Name == null || action.AnimationOffset < 0 || action.AnimationSize <= 0)
                            continue;

                        try
                        {
                            if (verbose)
                                Console.WriteLine($"Processing action: {action.Name} (Offset: 0x{action.AnimationOffset:X}, Size: 0x{action.AnimationSize:X})");

                            // Read animation data from AJ file
                            reader.BaseStream.Position = action.AnimationOffset;
                            byte[] animData = reader.ReadBytes(action.AnimationSize);

                            if (animData.Length == 0)
                                continue;

                            // Create output file name
                            string safeFileName = MakeSafeFileName(action.Name);
                            string outputFile = Path.Combine(outputDir, $"{safeFileName}.dat");

                            // Save the animation to a file
                            File.WriteAllBytes(outputFile, animData);
                            
                            if (verbose)
                                Console.WriteLine($"  Exported: {safeFileName}");
                            
                            // Export as JSON if requested
                            if (exportJson)
                            {
                                try
                                {
                                    ExportAnimationAsJson(animData, action.Name, outputDir, verbose);
                                }
                                catch (Exception ex)
                                {
                                    Console.WriteLine($"  Warning: Failed to export JSON for '{action.Name}': {ex.Message}");
                                }
                            }
                            
                            // Export as .anim if requested
                            if (exportAnim)
                            {
                                try
                                {
                                    ExportAnimationAsAnim(animData, action.Name, outputDir, verbose);
                                }
                                catch (Exception ex)
                                {
                                    Console.WriteLine($"  Warning: Failed to export .anim for '{action.Name}': {ex.Message}");
                                }
                            }
                            
                            extractedCount++;
                        }
                        catch (Exception ex)
                        {
                            Console.WriteLine($"  Error processing action '{action.Name}': {ex.Message}");
                        }
                    }
                }

                // Also process animation symbols from AJ file that might not be in the action table
                foreach (string symbol in ajManager.GetAnimationSymbols())
                {
                    // Skip if we've already extracted this symbol
                    if (actionTable.Any(a => a.Name == symbol))
                        continue;

                    try
                    {
                        // Get animation data
                        byte[] animData = ajManager.GetAnimationData(symbol);
                        if (animData == null || animData.Length == 0)
                            continue;

                        // Create a valid filename from the symbol
                        string safeSymbol = MakeSafeFileName(symbol);
                        string outputFile = Path.Combine(outputDir, $"{safeSymbol}.dat");

                        // Save the animation to a file
                        File.WriteAllBytes(outputFile, animData);
                        
                        if (verbose)
                            Console.WriteLine($"Exported additional symbol: {safeSymbol}");
                        
                        // Export as JSON if requested
                        if (exportJson)
                        {
                            try
                            {
                                ExportAnimationAsJson(animData, symbol, outputDir, verbose);
                            }
                            catch (Exception ex)
                            {
                                Console.WriteLine($"Warning: Failed to export JSON for '{symbol}': {ex.Message}");
                            }
                        }
                        
                        extractedCount++;
                    }
                    catch (Exception ex)
                    {
                        Console.WriteLine($"Failed to export animation '{symbol}': {ex.Message}");
                    }
                }

                Console.WriteLine($"Successfully exported {extractedCount} animations to {outputDir}");

                // Create a metadata file with information about the export
                if (exportJson)
                {
                    try
                    {
                        var metadata = new
                        {
                            BaseFile = Path.GetFileName(baseFile),
                            AJFile = Path.GetFileName(ajFile),
                            ExportDate = DateTime.Now.ToString("yyyy-MM-dd HH:mm:ss"),
                            AnimationCount = extractedCount,
                            FighterName = GetFighterName(baseFile),
                            Actions = actionTable.Where(a => a.Name != null).Select(a => new 
                            {
                                Name = a.Name,
                                AnimationOffset = a.AnimationOffset,
                                AnimationSize = a.AnimationSize,
                                Flags = a.Flags
                            }).ToArray()
                        };

                        string jsonString = JsonSerializer.Serialize(metadata, new JsonSerializerOptions { WriteIndented = true });
                        File.WriteAllText(Path.Combine(outputDir, "_metadata.json"), jsonString);
                        
                        if (verbose)
                            Console.WriteLine("Created metadata file: _metadata.json");
                    }
                    catch (Exception ex)
                    {
                        Console.WriteLine($"Warning: Failed to create metadata file: {ex.Message}");
                    }
                }
            }
            catch (Exception ex)
            {
                Console.WriteLine($"Error processing fighter animations: {ex.Message}");
                throw;
            }
        }

        private static string MakeSafeFileName(string name)
        {
            // Replace invalid filename characters with underscores
            foreach (char c in Path.GetInvalidFileNameChars())
            {
                name = name.Replace(c, '_');
            }
            return name;
        }

        /// <summary>
        /// Exports animation data as JSON with more detailed information
        /// </summary>
        private static void ExportAnimationAsJson(byte[] animData, string symbol, string outputDir, bool verbose)
        {
            try
            {
                // Parse the animation data
                HSDRawFile animFile = new HSDRawFile(animData);
                if (animFile.Roots.Count == 0 || animFile.Roots[0].Data == null)
                {
                    if (verbose)
                        Console.WriteLine($"  Warning: No valid animation data found for {symbol}");
                    return;
                }

                // Check if it's a FigaTree animation
                if (animFile.Roots[0].Data is HSD_FigaTree figaTree)
                {
                    // Create animation info object
                    var animInfo = new
                    {
                        Name = symbol,
                        FrameCount = figaTree.FrameCount,
                        Type = figaTree.Type,
                        Nodes = figaTree.Nodes.Select((node, index) => new
                        {
                            JointIndex = index,
                            TrackCount = node.Tracks.Count,
                            Tracks = node.Tracks.Select(track => new
                            {
                                TrackType = track.JointTrackType.ToString(),
                                StartFrame = track.StartFrame,
                                DataLength = track.DataLength,
                                BufferSize = track.Buffer?.Length ?? 0
                            }).ToArray()
                        }).ToArray()
                    };

                    // Save as JSON
                    string safeSymbol = MakeSafeFileName(symbol);
                    string jsonPath = Path.Combine(outputDir, $"{safeSymbol}.json");
                    string jsonString = JsonSerializer.Serialize(animInfo, new JsonSerializerOptions { WriteIndented = true });
                    File.WriteAllText(jsonPath, jsonString);

                    if (verbose)
                        Console.WriteLine($"  Exported JSON data for: {safeSymbol}");
                }
                else
                {
                    if (verbose)
                        Console.WriteLine($"  Warning: {symbol} is not a valid FigaTree animation");
                }
            }
            catch (Exception ex)
            {
                Console.WriteLine($"  Error exporting JSON for {symbol}: {ex.Message}");
            }
        }

        /// <summary>
        /// Exports animation data as a Maya .anim file with proper value scaling
        /// </summary>
        private static void ExportAnimationAsAnim(byte[] animData, string symbol, string outputDir, bool verbose)
        {
            try
            {
                // Create output file path
                string safeSymbol = MakeSafeFileName(symbol);
                string animPath = Path.Combine(outputDir, $"{safeSymbol}.anim");
                
                // Use MayaAnimExporter to export with proper scaling
                MayaAnimExporter.ExportAnimation(animPath, animData, symbol);

                if (verbose)
                    Console.WriteLine($"  Exported .anim file for: {safeSymbol}");
            }
            catch (Exception ex)
            {
                Console.WriteLine($"  Error exporting .anim for {symbol}: {ex.Message}");
            }
        }

        /// <summary>
        /// Displays the usage information for the tool
        /// </summary>
        private static void ShowUsage()
        {
            Console.WriteLine("HSDCliAnimExporter - Extracts animations from Melee AJ.dat and base .dat files");
            Console.WriteLine("Usage Mode 1 - Named parameters (preferred):");
            Console.WriteLine("  HSDCliAnimExporter.exe -inputFile <input_file.dat> -outputDir <output_directory>");
            Console.WriteLine("  HSDCliAnimExporter.exe -baseFile <base_file.dat> -ajFile <aj_file.dat> -outputDir <output_directory>");
            Console.WriteLine();
            Console.WriteLine("Usage Mode 2 - Positional arguments (legacy):");
            Console.WriteLine("  HSDCliAnimExporter.exe <input_file.dat> <output_directory>");
            Console.WriteLine("  HSDCliAnimExporter.exe <base_file.dat> <aj_file.dat> <output_directory>");
            Console.WriteLine();
            Console.WriteLine("Parameters:");
            Console.WriteLine("  -inputFile <path>  - Path to the input .dat file (AJ.dat or base .dat)");
            Console.WriteLine("  -baseFile <path>   - Path to the fighter's base .dat file (e.g., PlMs.dat)");
            Console.WriteLine("  -ajFile <path>     - Path to the fighter's AJ.dat file (e.g., PlMsAJ.dat)");
            Console.WriteLine("  -outputDir <path>  - Directory where animations will be exported");
            Console.WriteLine();
            Console.WriteLine("Options:");
            Console.WriteLine("  --json            - Also export animations in JSON format");
            Console.WriteLine("  --anim            - Export animations in Maya .anim format (enabled by default)");
            Console.WriteLine("  --verbose         - Display detailed information during processing");
            Console.WriteLine();
            Console.WriteLine("Examples:");
            Console.WriteLine("  HSDCliAnimExporter.exe -inputFile \"PlCaAJ.dat\" -outputDir \"output\\captain\"");
            Console.WriteLine("  HSDCliAnimExporter.exe -baseFile \"PlMs.dat\" -ajFile \"PlMsAJ.dat\" -outputDir \"output\\marth\" --json");
        }

        /// <summary>
        /// Attempts to extract the fighter name from the file path
        /// </summary>
        private static string GetFighterName(string filePath)
        {
            string fileName = Path.GetFileNameWithoutExtension(filePath);
            
            // Try to extract the fighter code (e.g., "Ms" from "PlMs.dat")
            if (fileName.StartsWith("Pl") && fileName.Length >= 4)
            {
                return fileName.Substring(2, 2);
            }
            
            return fileName;
        }
    }
}
