using System;
using System.Collections.Generic;
using System.IO;
using System.Web.Script.Serialization;

public static class DrawingParameterConfig
{
    public sealed class GeometricTolerance
    {
        public string feature;
        public string symbol;
        public double value;
        public string datum;
    }

    private static Dictionary<string, object> Load(string path)
    {
        if (String.IsNullOrWhiteSpace(path)) throw new InvalidOperationException("Drawing parameter JSON is required.");
        var root = new JavaScriptSerializer().DeserializeObject(File.ReadAllText(path)) as Dictionary<string, object>;
        if (root == null) throw new InvalidOperationException("Invalid drawing parameter JSON.");
        return root;
    }

    public static Dictionary<string,string> FitCodes(string path)
    {
        var result=new Dictionary<string,string>();
        var root=Load(path);
        if(root.ContainsKey("fit_tolerances"))
            foreach(Dictionary<string,object> item in (object[])root["fit_tolerances"])
                result.Add((string)item["dimension"],(string)item["fit"]);
        return result;
    }

    public static Dictionary<string,string> DatumDimensions(string path)
    {
        var map = new Dictionary<string,string>();
        foreach (var pair in (Dictionary<string,object>)Load(path)["datums"])
        {
            var data = (Dictionary<string,object>)pair.Value;
            map.Add(pair.Key,(string)data["dimension"]);
        }
        if (map.Count == 0) throw new InvalidDataException("No datum dimensions.");
        return map;
    }

    public static GeometricTolerance[] GeometricTolerances(string path)
    {
        var root = Load(path);
        var values = root["geometric_tolerances"] as object[];
        if (values == null || values.Length == 0) throw new InvalidOperationException("geometric_tolerances is missing or empty.");
        var result = new GeometricTolerance[values.Length];
        for (int i = 0; i < values.Length; i++)
        {
            var item = values[i] as Dictionary<string, object>;
            if (item == null || !item.ContainsKey("feature") || !item.ContainsKey("symbol") || !item.ContainsKey("value"))
                throw new InvalidOperationException("Every geometric tolerance needs feature, symbol, and value.");
            result[i] = new GeometricTolerance { feature = (string)item["feature"], symbol = (string)item["symbol"], value = Convert.ToDouble(item["value"]), datum = item.ContainsKey("datum") ? item["datum"] as string : "" };
        }
        return result;
    }

    public static GeometricTolerance FindTolerance(string path, string feature, string symbol)
    {
        foreach (var item in GeometricTolerances(path))
            if (String.Equals(item.feature, feature, StringComparison.OrdinalIgnoreCase) && String.Equals(item.symbol, symbol, StringComparison.OrdinalIgnoreCase)) return item;
        throw new InvalidOperationException("Missing geometric tolerance " + feature + "/" + symbol);
    }

    public static string[] TechnicalRequirements(string path)
    {
        var root = Load(path);
        if (root == null || !root.ContainsKey("technical_requirements"))
            throw new InvalidOperationException("technical_requirements is missing from drawing parameters.");
        var values = root["technical_requirements"] as object[];
        if (values == null || values.Length < 1) throw new InvalidOperationException("At least one technical requirement is required.");
        var result = new string[values.Length];
        for (int i = 0; i < values.Length; i++)
        {
            result[i] = values[i] as string;
            if (String.IsNullOrWhiteSpace(result[i])) throw new InvalidOperationException("Technical requirement " + (i + 1) + " is empty.");
        }
        return result;
    }
}
