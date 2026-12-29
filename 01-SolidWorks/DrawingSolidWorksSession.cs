using System;
using System.Diagnostics;
using System.Runtime.InteropServices;
using System.Runtime.InteropServices.ComTypes;
using SolidWorks.Interop.sldworks;

// The worker owns the COM reference. Child processes can only bind to this
// particular session. Never activate a fallback instance in a child.
public sealed class DrawingSolidWorksSession
{
    const string ProgId = "SldWorks.Application.31";
    const string Key = "DrawingOwnedSolidWorks";
    readonly ISldWorks app;
    readonly Process process;
    // The parent keeps the COM marshal packet alive until all stage workers exit.
    IStream registration;
    public string Ticket { get; private set; }

    public int Id { get { return process.Id; } }
    public DateTime StartTime { get; private set; }
    public string Identity { get { return Id + ":" + StartTime.ToUniversalTime().Ticks; } }

    DrawingSolidWorksSession(ISldWorks application, Process owned)
    {
        app = application;
        process = owned;
        StartTime = owned.StartTime;
    }

    static void Check(ISldWorks candidate, string expected)
    {
        if (candidate == null) throw new InvalidOperationException("No SolidWorks application.");
        int id = candidate.GetProcessID();
        Process[] running = Process.GetProcessesByName("SLDWORKS");
        try
        {
            if (running.Length != 1 || running[0].Id != id ||
                expected != id + ":" + running[0].StartTime.ToUniversalTime().Ticks)
                throw new InvalidOperationException("Unexpected SolidWorks process or startup time. Expected " + expected);
        }
        finally { foreach (var item in running) item.Dispose(); }
        // An automation session may set UserControlBackground while loading a
        // drawing. Ownership is established before opening anything, not by this flag.
        if (candidate.GetDocumentCount()!=0)
            throw new InvalidOperationException("Unexpected open document in the SolidWorks session.");
    }

    public static DrawingSolidWorksSession Launch()
    {
        // Check again immediately before activation. A COM object alone does
        // not prove that the server was launched by this call.
        if (Process.GetProcessesByName("SLDWORKS").Length != 0)
            throw new InvalidOperationException("SLDWORKS appeared before activation.");
        DateTime before = DateTime.UtcNow;
        var application = (ISldWorks)Activator.CreateInstance(Type.GetTypeFromProgID(ProgId, true));
        var owned = Process.GetProcessById(application.GetProcessID());
        var session = new DrawingSolidWorksSession(application, owned);
        if (session.StartTime.ToUniversalTime() < before || application.GetDocumentCount() != 0 ||
            !application.RevisionNumber().StartsWith("31.", StringComparison.Ordinal))
            throw new InvalidOperationException("Cannot establish ownership of a new, empty SolidWorks 2023 instance.");
        Check(application, session.Identity);
        try
        {
            session.Publish();
            AppDomain.CurrentDomain.SetData(Key, application);
        }
        catch
        {
            if (application.GetDocumentCount()==0) application.ExitApp();
            throw;
        }
        return session;
    }

    [DllImport("ole32.dll", PreserveSig=false)]
    static extern void CreateStreamOnHGlobal(IntPtr memory, [MarshalAs(UnmanagedType.Bool)] bool free, out IStream stream);
    [DllImport("ole32.dll", PreserveSig=false)]
    static extern void CoMarshalInterface(IStream stream, ref Guid iid,
        [MarshalAs(UnmanagedType.IUnknown)] object obj, int context, IntPtr unused, int flags);
    [DllImport("ole32.dll", PreserveSig=false)]
    static extern void CoUnmarshalInterface(IStream stream, ref Guid iid, [MarshalAs(UnmanagedType.IUnknown)] out object obj);
    [DllImport("ole32.dll", PreserveSig=false)]
    static extern void CoReleaseMarshalData(IStream stream);

    // A hidden SW2023 instance is not guaranteed to publish itself in the ROT.
    // Pass its COM interface only through the environment inherited by stage
    // children. No files, system-wide registration or additional SW activation.
    void Publish()
    {
        CreateStreamOnHGlobal(IntPtr.Zero,true,out registration);
        Guid iid=typeof(ISldWorks).GUID;
        CoMarshalInterface(registration,ref iid,app,0,IntPtr.Zero,1); // LOCAL, TABLESTRONG
        System.Runtime.InteropServices.ComTypes.STATSTG info;
        registration.Stat(out info,1);
        byte[] data=new byte[checked((int)info.cbSize)];
        registration.Seek(0,0,IntPtr.Zero);
        registration.Read(data,data.Length,IntPtr.Zero);
        Ticket=Convert.ToBase64String(data);
    }

    public static void Attach(string identity, string ticket)
    {
        byte[] data=Convert.FromBase64String(ticket);
        IStream stream;
        CreateStreamOnHGlobal(IntPtr.Zero,true,out stream);
        try
        {
            stream.Write(data,data.Length,IntPtr.Zero);
            stream.Seek(0,0,IntPtr.Zero);
            Guid iid=typeof(ISldWorks).GUID;
            object obj;
            CoUnmarshalInterface(stream,ref iid,out obj);
            var candidate=obj as ISldWorks;
            Check(candidate,identity);
            AppDomain.CurrentDomain.SetData(Key,candidate);
        }
        finally { Marshal.ReleaseComObject(stream); }
    }

    public void ExitOwned()
    {
        registration.Seek(0,0,IntPtr.Zero);
        CoReleaseMarshalData(registration);
        Marshal.ReleaseComObject(registration);
        if (!Object.ReferenceEquals(AppDomain.CurrentDomain.GetData(Key), app))
            throw new InvalidOperationException("Lost the original SolidWorks reference.");
        Check(app, Identity);
        if (app.Visible && app.UserControl)
            throw new InvalidOperationException("Visible interactive session. Refusing to exit.");
        app.ExitApp();
        AppDomain.CurrentDomain.SetData(Key, null);
        Marshal.FinalReleaseComObject(app);
    }
}
