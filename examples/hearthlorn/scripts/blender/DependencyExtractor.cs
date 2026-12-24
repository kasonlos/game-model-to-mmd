// Dependency-aware wrapper around the locally installed AnimeStudio CLI.
//
// Why this exists: the out-of-the-box CLI can load a CABMap (ResolveDependencies=true)
// or export, but its MapOp control flow does not do both in one invocation. This
// wrapper first loads the CABMap through the normal Program.Run path, then invokes
// Program.Run again with MapOp=None while the static dependency resolver is active.
using System;
using System.IO;
using System.Linq;
using System.Text.RegularExpressions;
using AnimeStudio;
using AnimeStudio.CLI;

internal static class DependencyExtractor
{
    private static int Main(string[] args)
    {
        if (args.Length < 4)
        {
            Console.Error.WriteLine("Usage: DependencyExtractor <cabMapName> <input block> <output dir> <name regex> [more regex ...]");
            return 2;
        }

        string cabMapName = args[0];
        var input = new FileInfo(args[1]);
        var output = new DirectoryInfo(args[2]);
        Regex[] names = args.Skip(3).Select(p => new Regex(p, RegexOptions.IgnoreCase)).ToArray();
        Regex[] containers = new Regex[0];
        LoggerEvent[] logFlags = new[] { LoggerEvent.Info, LoggerEvent.Warning, LoggerEvent.Error };

        Console.WriteLine("[Extractor] Step 1: load CAB map and enable dependency resolution");
        Program.Run(new Options
        {
            Silent = false,
            LoggerFlags = logFlags,
            TypeFilter = new[] { "Animator" },
            NameFilter = new[] { new Regex("^$") },
            ContainerFilter = containers,
            GameName = "SR",
            MapOp = MapOpType.CABMap,
            MapType = ExportListType.JSON,
            MapName = cabMapName,
            GroupAssetsType = AssetGroupOption.ByType,
            AssetExportType = ExportType.Convert,
            Input = input,
            Output = output,
        });

        Console.WriteLine("[Extractor] Step 2: export Animator with resolved cross-bundle dependencies");
        Program.Run(new Options
        {
            Silent = false,
            LoggerFlags = logFlags,
            TypeFilter = new[] { "Animator" },
            NameFilter = names,
            ContainerFilter = containers,
            GameName = "SR",
            MapOp = MapOpType.None,
            MapType = ExportListType.JSON,
            MapName = cabMapName,
            GroupAssetsType = AssetGroupOption.ByType,
            AssetExportType = ExportType.Convert,
            Input = input,
            Output = output,
        });
        return 0;
    }
}
