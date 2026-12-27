using System;
using System.Collections.Generic;
using System.IO;
using System.Web.Script.Serialization;

public static class DrawingParameterConfig
{
    public static string[] TechnicalRequirements(string path)
    {
        if (String.IsNullOrWhiteSpace(path)) throw new InvalidOperationException("Drawing parameter JSON is required.");
        var json = File.ReadAllText(path);
        var root = new JavaScriptSerializer().DeserializeObject(json) as Dictionary<string, object>;
        if (root == null || !root.ContainsKey("technical_requirements"))
            throw new InvalidOperationException("technical_requirements is missing from drawing parameters.");
        var values = root["technical_requirements"] as object[];
        if (values == null || values.Length != 7) throw new InvalidOperationException("Exactly seven technical requirements are required.");
        var result = new string[values.Length];
        for (int i = 0; i < values.Length; i++)
        {
            result[i] = values[i] as string;
            if (String.IsNullOrWhiteSpace(result[i])) throw new InvalidOperationException("Technical requirement " + (i + 1) + " is empty.");
        }
        return result;
    }
}
