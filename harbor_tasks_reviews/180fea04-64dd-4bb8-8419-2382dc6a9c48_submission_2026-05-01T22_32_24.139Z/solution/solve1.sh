#!/bin/bash
set -euo pipefail

cat > /app/hydronet/litedb-cli/Program.cs << 'CSHARPEOF'
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text.Json;
using LiteDB;

class Program
{
    static readonly string DbPath = "/app/hydronet/network.db";

    static void Main(string[] args)
    {
        if (args.Length < 2)
        {
            Console.Error.WriteLine("Usage: litedb-cli <command> <collection> [args]");
            Environment.Exit(1);
        }

        string command = args[0];
        string collection = args[1];

        using var db = new LiteDatabase(DbPath);
        var col = db.GetCollection(collection);

        switch (command)
        {
            case "import":
                if (args.Length < 3)
                {
                    Console.Error.WriteLine("import requires a file path");
                    Environment.Exit(1);
                }
                string? key = null;
                string filePath = args[2];
                for (int i = 3; i < args.Length; i++)
                {
                    if (args[i] == "--key" && i + 1 < args.Length)
                    {
                        key = args[++i];
                    }
                }
                ImportCollection(col, filePath, key);
                break;

            case "export":
                ExportCollection(col);
                break;

            case "query":
                if (args.Length < 3)
                {
                    Console.Error.WriteLine("query requires an id");
                    Environment.Exit(1);
                }
                QueryById(col, args[2]);
                break;

            default:
                Console.Error.WriteLine($"Unknown command: {command}");
                Environment.Exit(1);
                break;
        }
    }

    static void ImportCollection(ILiteCollection<BsonDocument> col, string filePath, string? key)
    {
        string json = File.ReadAllText(filePath);
        using var doc = JsonDocument.Parse(json);

        JsonElement root = doc.RootElement;
        if (key != null)
            root = root.GetProperty(key);

        int count = 0;
        foreach (var item in root.EnumerateArray())
        {
            var bson = JsonToBson(item);
            col.Insert(bson);
            count++;
        }
        Console.Error.WriteLine($"Imported {count} documents into {col.Name}");
    }

    static void ExportCollection(ILiteCollection<BsonDocument> col)
    {
        Console.Write("[");
        bool first = true;
        foreach (var doc in col.FindAll())
        {
            if (!first) Console.Write(",");
            first = false;
            Console.Write("\n  ");
            Console.Write(BsonToJson(doc));
        }
        if (!first) Console.WriteLine();
        Console.WriteLine("]");
    }

    static void QueryById(ILiteCollection<BsonDocument> col, string id)
    {
        var doc = col.FindOne(Query.EQ("id", id));
        if (doc == null)
        {
            Console.Error.WriteLine($"Not found: {id}");
            Environment.Exit(1);
        }
        Console.WriteLine(BsonToJson(doc));
    }

    static BsonDocument JsonToBson(JsonElement elem)
    {
        var doc = new BsonDocument();
        foreach (var prop in elem.EnumerateObject())
        {
            doc[prop.Name] = JsonValueToBson(prop.Value);
        }
        return doc;
    }

    static BsonValue JsonValueToBson(JsonElement val)
    {
        switch (val.ValueKind)
        {
            case JsonValueKind.String:
                return new BsonValue(val.GetString());
            case JsonValueKind.Number:
                if (val.TryGetInt64(out long l) && val.GetRawText().IndexOf('.') < 0)
                    return new BsonValue(l);
                return new BsonValue(val.GetDouble());
            case JsonValueKind.True:
                return new BsonValue(true);
            case JsonValueKind.False:
                return new BsonValue(false);
            case JsonValueKind.Array:
                var arr = new BsonArray();
                foreach (var item in val.EnumerateArray())
                    arr.Add(JsonValueToBson(item));
                return arr;
            case JsonValueKind.Object:
                return JsonToBson(val);
            default:
                return BsonValue.Null;
        }
    }

    static string BsonToJson(BsonDocument doc)
    {
        var pairs = new List<string>();
        foreach (var key in doc.Keys)
        {
            if (key == "_id") continue;
            pairs.Add($"\"{key}\": {BsonValToJson(doc[key])}");
        }
        return "{" + string.Join(", ", pairs) + "}";
    }

    static string BsonValToJson(BsonValue val)
    {
        if (val.IsString) return $"\"{val.AsString}\"";
        if (val.IsDouble) return val.AsDouble.ToString("G");
        if (val.IsInt64) return val.AsInt64.ToString();
        if (val.IsInt32) return val.AsInt32.ToString();
        if (val.IsBoolean) return val.AsBoolean ? "true" : "false";
        if (val.IsArray)
            return "[" + string.Join(", ", val.AsArray.Select(BsonValToJson)) + "]";
        if (val.IsDocument) return BsonToJson(val.AsDocument);
        return "null";
    }
}
CSHARPEOF

cd /app/hydronet/litedb-cli && dotnet build -c Release --nologo -v q

dotnet run --project /app/hydronet/litedb-cli -- import junctions /app/hydronet/data/network.json --key junctions
dotnet run --project /app/hydronet/litedb-cli -- import pipes /app/hydronet/data/network.json --key pipes
dotnet run --project /app/hydronet/litedb-cli -- import reservoirs /app/hydronet/data/network.json --key reservoirs
dotnet run --project /app/hydronet/litedb-cli -- import pumps /app/hydronet/data/network.json --key pumps
dotnet run --project /app/hydronet/litedb-cli -- import materials /app/hydronet/data/materials.json
