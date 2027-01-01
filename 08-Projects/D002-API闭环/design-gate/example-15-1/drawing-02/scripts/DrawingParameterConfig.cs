using System;
using SolidWorks.Interop.sldworks;
using System.Collections.Generic;
using System.IO;
using System.Web.Script.Serialization;

public static class DrawingParameterConfig
{
    public sealed class Bore
    {
        public string feature,fit;
        public double cylinder_depth_mm,tolerance_mm;
        public double actual,diameter,total;
        public string text;
    }

    public static string GeneralRa(string path)
    {
        foreach(Dictionary<string,object> row in (object[])Load(path)["surface_roughness"])
            if((string)row["feature"]=="other_surfaces")
                return Convert.ToDouble(row["value"]).ToString("0.###",System.Globalization.CultureInfo.InvariantCulture);
        throw new InvalidDataException("Missing general finish");
    }

    public static Bore ReadBore(string path, SolidWorks.Interop.sldworks.IView view, TextWriter log)
    {
        var root=Load(path);
        if(!root.ContainsKey("hole_annotation")) return null;
        var json=new JavaScriptSerializer();
        var b=json.Deserialize<Bore>(json.Serialize(root["hole_annotation"]));
        var part=(IPartDoc)view.ReferencedDocument;
        var feature=(IFeature)part.FeatureByName(b.feature);
        var def=(IWizardHoleFeatureData2)feature.GetDefinition();
        double max=0;
        foreach(IFace2 face in (Array)feature.GetFaces())
        {
            var surface=(ISurface)face.GetSurface();
            max=Math.Max(max,((double[])face.GetBox())[3]);
            if(!surface.IsCylinder()) continue;
            var cyl=(double[])surface.CylinderParams;
            if(Math.Abs(cyl[3])<0.999999 || Math.Abs(cyl[1])+Math.Abs(cyl[2])>1e-8) continue;
            double lo=double.PositiveInfinity,hi=double.NegativeInfinity;
            foreach(IEdge edge in (Array)face.GetEdges())
            {
                var curve=(ICurve)edge.GetCurve();
                if(!curve.IsCircle()) continue;
                var ring=(double[])curve.CircleParams;
                lo=Math.Min(lo,ring[0]); hi=Math.Max(hi,ring[0]);
            }
            if(hi-lo>b.actual/1000) { b.actual=(hi-lo)*1000; b.diameter=cyl[6]*2000; }
        }
        b.total=max*1000;
        b.text=String.Format(System.Globalization.CultureInfo.InvariantCulture,
            "{0}-{1}  有效深 {2:0.###}\n底孔 Φ{3:0.###} 孔深 {4:0.###}",
            def.FastenerSize,b.fit,def.ThreadDepth*1000,b.diameter,b.cylinder_depth_mm);
        log.WriteLine("BORE feature={0} cylinder_mm={1:R} total_mm={2:R} callout={3} tolerance_mm={4}",
            b.feature,b.actual,b.total,b.text.Replace("\n"," "),b.tolerance_mm);
        if(!(b.actual>0 && b.tolerance_mm>0 && b.tolerance_mm<=0.05 &&
             Math.Abs(b.actual-b.cylinder_depth_mm)<=b.tolerance_mm))
            throw new InvalidDataException("Cylinder depth mismatch");
        return b;
    }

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
