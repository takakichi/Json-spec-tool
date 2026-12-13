using System;
using System.IO;
using System.Text;
using Newtonsoft.Json;
using Newtonsoft.Json.Linq;

internal static class Program
{
    private const string Usage = "Usage: JsonReadCheck.exe SAMPLE";

    private static int Main(string[] args)
    {
        if (args.Length == 1 && (args[0] == "--help" || args[0] == "-h"))
        {
            Console.WriteLine(Usage);
            return 0;
        }

        if (args.Length != 1 || args[0].StartsWith("-", StringComparison.Ordinal))
        {
            Console.Error.WriteLine(Usage);
            return 2;
        }

        string path = args[0];
        try
        {
            byte[] bytes = File.ReadAllBytes(path);
            if (bytes.Length >= 3 && bytes[0] == 0xef && bytes[1] == 0xbb && bytes[2] == 0xbf)
            {
                Console.Error.WriteLine("{0}: UTF-8 BOM at byte 1", path);
                return 1;
            }

            string text = new UTF8Encoding(false, true).GetString(bytes);
            using (var source = new StringReader(text))
            using (var reader = new JsonTextReader(source))
            {
                reader.DateParseHandling = DateParseHandling.None;
                reader.FloatParseHandling = FloatParseHandling.Double;
                JToken.ReadFrom(reader);
                if (reader.Read())
                {
                    Console.Error.WriteLine(
                        "{0}: unexpected trailing JSON token at line {1}, column {2}",
                        path, reader.LineNumber, reader.LinePosition);
                    return 1;
                }
            }

            return 0;
        }
        catch (DecoderFallbackException error)
        {
            Console.Error.WriteLine("{0}: invalid UTF-8 at byte {1}", path, error.Index + 1);
            return 1;
        }
        catch (JsonException error)
        {
            Console.Error.WriteLine("{0}: {1}", path, error.Message);
            return 1;
        }
        catch (Exception error) when (error is IOException || error is UnauthorizedAccessException
            || error is ArgumentException || error is NotSupportedException)
        {
            Console.Error.WriteLine("{0}: {1}", path, error.Message);
            return 2;
        }
    }
}
