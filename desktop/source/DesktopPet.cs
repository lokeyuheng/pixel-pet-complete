using System;
using System.Collections.Generic;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.IO;
using System.Windows.Forms;
using System.Web.Script.Serialization;
using Microsoft.Web.WebView2.Core;
using Microsoft.Web.WebView2.WinForms;

internal class PetWindow : Form {
    public Image Sprite;
    public PetWindow() {
        FormBorderStyle = FormBorderStyle.None;
        BackColor = Color.Magenta;
        TransparencyKey = BackColor;
        TopMost = true;
        ShowInTaskbar = false;
        DoubleBuffered = true;
        StartPosition = FormStartPosition.Manual;
    }
    protected override bool ShowWithoutActivation { get { return true; } }
    protected override CreateParams CreateParams {
        get { var p = base.CreateParams; p.ExStyle |= 0x08000000 | 0x80; return p; }
    }
    protected override void OnPaint(PaintEventArgs e) {
        if (Sprite == null) return;
        e.Graphics.InterpolationMode = InterpolationMode.NearestNeighbor;
        e.Graphics.PixelOffsetMode = PixelOffsetMode.Half;
        e.Graphics.DrawImage(Sprite, ClientRectangle);
    }
}

internal class Companion : ApplicationContext {
    internal readonly WebView2 Web = new WebView2();
    internal readonly PetWindow Pet = new PetWindow();
    readonly Form preview = new Form();
    readonly NotifyIcon tray = new NotifyIcon();
    readonly ContextMenuStrip menu = new ContextMenuStrip();
    readonly Timer timer = new Timer();
    readonly JavaScriptSerializer json = new JavaScriptSerializer { MaxJsonLength = 8000000 };
    internal readonly ToolStripMenuItem CameraItem = new ToolStripMenuItem("Turn camera on");
    internal event Action<Dictionary<string,object>> Report;
    bool ready, pending, wanted, exiting, fullscreen;
    Rectangle previousBounds;
    FormWindowState previousState;
    const int Scale = 2;
    const string Origin = "https://desktop-pet.example";
    public Companion() {
        Pet.ClientSize = new Size(112*Scale,112*Scale);
        CameraItem.Click += delegate { Toggle(); };
        menu.Items.Add(CameraItem);
        menu.Items.Add("Customize from photo…", null, delegate {
            if (!ready) return;
            preview.Show();
            preview.Activate();
            Post(new {op="customize"});
        });
        foreach (string name in new[]{"Cat","Dog"}) {
            var item = menu.Items.Add(name);
            item.Click += delegate { Post(new {op="species",name=name.ToLowerInvariant()}); };
        }
        menu.Items.Add("Quit", null, delegate { ExitThread(); });
        CameraItem.Enabled = false;
        Pet.ContextMenuStrip = menu;
        Pet.MouseClick += delegate(object s, MouseEventArgs e) { if(e.Button == MouseButtons.Left) ShowControls(); };
        tray.Icon = Icon.ExtractAssociatedIcon(Application.ExecutablePath);
        tray.Text = "Desktop Pet - camera off";
        tray.ContextMenuStrip = menu;
        tray.MouseClick += delegate(object s, MouseEventArgs e) { if(e.Button == MouseButtons.Left) ShowControls(); };
        tray.Visible = true;
        preview.Text = "Pixel Pet";
        var available = Screen.PrimaryScreen.WorkingArea;
        preview.MinimumSize = new Size(480,390);
        preview.ClientSize = new Size(Math.Min(1000,available.Width-60),Math.Min(740,available.Height-90));
        preview.StartPosition = FormStartPosition.CenterScreen;
        preview.TopMost = true;
        Web.Dock = DockStyle.Fill; preview.Controls.Add(Web);
        preview.FormClosing += delegate(object s, FormClosingEventArgs e) {
            if(!exiting && e.CloseReason == CloseReason.UserClosing) { e.Cancel=true; Off(); }
        };
        timer.Interval = 50;
        timer.Tick += delegate {
            if(!ready || pending) return;
            var area = Screen.PrimaryScreen.WorkingArea;
            pending = true;
            Post(new {op="tick", w=area.Width/Scale, h=area.Height/Scale});
        };
    }
    public async void Start() {
        try {
            string dir = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),"PixelPetDesktop","WebView");
            var env = await CoreWebView2Environment.CreateAsync(null,dir);
            var handle = preview.Handle; handle = Web.Handle;
            await Web.EnsureCoreWebView2Async(env);
            var core = Web.CoreWebView2;
            core.SetVirtualHostNameToFolderMapping("desktop-pet.example", Path.Combine(AppDomain.CurrentDomain.BaseDirectory,"assets"), CoreWebView2HostResourceAccessKind.DenyCors);
            core.NavigationStarting += delegate(object s, CoreWebView2NavigationStartingEventArgs e) {
                if(e.Uri != Origin+"/index.html") e.Cancel=true;
            };
            core.NewWindowRequested += delegate(object s, CoreWebView2NewWindowRequestedEventArgs e) { e.Handled=true; };
            core.PermissionRequested += delegate(object s, CoreWebView2PermissionRequestedEventArgs e) {
                e.State = CoreWebView2PermissionState.Deny;
                e.SavesInProfile = false;
            };
            core.WebMessageReceived += delegate(object s, CoreWebView2WebMessageReceivedEventArgs e) {
                if(exiting || e.Source != Origin+"/index.html") return;
                try { Receive(json.Deserialize<Dictionary<string,object>>(e.TryGetWebMessageAsString())); }
                catch(Exception err) { Fatal(err.Message); }
            };
            core.ProcessFailed += delegate { if(!exiting) Fatal("The pet renderer stopped. Please reopen Desktop Pet."); };
            core.Navigate(Origin+"/index.html");
        } catch(Exception err) { Fatal(err.Message); }
    }
    void Post(object value) { if(ready && !exiting) Web.CoreWebView2.PostWebMessageAsJson(json.Serialize(value)); }
    void Receive(Dictionary<string,object> msg) {
        string kind = (string)msg["kind"];
        if(kind=="ready") { ready=true; CameraItem.Enabled=true; timer.Start(); }
        if(kind=="frame") {
            var area = Screen.PrimaryScreen.WorkingArea;
            using(var ms = new MemoryStream(Convert.FromBase64String((string)msg["image"])))
            using(var im = Image.FromStream(ms)) {
                var old=Pet.Sprite; Pet.Sprite=new Bitmap(im); if(old!=null) old.Dispose();
            }
            Pet.Location = new Point(area.Left+Convert.ToInt32(msg["x"])*Scale,area.Top+Convert.ToInt32(msg["y"])*Scale);
            if(!fullscreen && !Pet.Visible) Pet.Show();
            Pet.Invalidate();
            pending=false;
        }
        if(kind=="recognize" && wanted) Recognize(Convert.ToInt32(msg["generation"]));
        if(kind=="photo") ProcessPhoto((string)msg["image"]);
        if(kind=="start" && !wanted) Toggle();
        if(kind=="stop") Off();
        if(kind=="endCapture") Off(false);
        if(kind=="fullscreen" && preview.Visible) SetFullscreen(!fullscreen);
        if(kind=="escape" && fullscreen) SetFullscreen(false);
        if(kind=="camera" && (string)msg["state"]=="error") {
            StopRecognition();
            wanted=false;
            CameraItem.Text="Retry camera"; tray.Text="Desktop Pet - camera unavailable";
            // The preview displays the device error and stays open for dismissal.
        }
        if(kind=="camera" && (string)msg["state"]=="running" && wanted) tray.Text="Desktop Pet - camera on";
        if(kind=="fatal") Fatal((string)msg["message"]);
        if(Report!=null) Report(msg);
    }
    System.Diagnostics.Process worker;

    static System.Diagnostics.ProcessStartInfo Python(string script) {
        string source = Path.Combine(AppDomain.CurrentDomain.BaseDirectory, "source");
        return new System.Diagnostics.ProcessStartInfo(Path.Combine(source,"python","python.exe"), "-B " + script) {
            WorkingDirectory = source, UseShellExecute = false, CreateNoWindow = true,
            RedirectStandardInput = true, RedirectStandardOutput = true
        };
    }

    void StopRecognition() {
        var old = worker;
        worker = null;
        if(old == null) return;
        try { if(!old.HasExited) old.Kill(); }
        catch(InvalidOperationException) { /* Already exited. */ }
        finally { old.Dispose(); }
    }

    async void Recognize(int generation) {
        var current = worker;
        try {
            if(current == null) current = worker = System.Diagnostics.Process.Start(Python("recognize.py"));
            string line = await System.Threading.Tasks.Task.Run(() => {
                current.StandardInput.WriteLine("next");
                current.StandardInput.Flush();
                return current.StandardOutput.ReadLine();
            });
            if(current != worker || !wanted || exiting) return;
            if(line == null) throw new IOException("The trained gesture worker stopped. Check the extracted source folder.");
            var result = json.Deserialize<Dictionary<string,object>>(line);
            result["generation"] = generation;
            Post(result);
        } catch(Exception error) {
            if(current != worker || !wanted || exiting) return;
            StopRecognition();
            Post(new {op="recognition", generation, error=error.Message});
        }
    }

    async void ProcessPhoto(string image) {
        try {
            string result = await System.Threading.Tasks.Task.Run(() => {
                var start = Python("photo.py");
                using(var process = System.Diagnostics.Process.Start(start)) {
                    byte[] bytes = Convert.FromBase64String(image);
                    process.StandardInput.BaseStream.Write(bytes,0,bytes.Length);
                    process.StandardInput.Close();
                    string output = process.StandardOutput.ReadToEnd();
                    process.WaitForExit();
                    if(process.ExitCode != 0) throw new Exception("Photo processing failed. Try a clear, centered pet photo and check the extracted app files.");
                    return output;
                }
            });
            if(!exiting) Web.CoreWebView2.PostWebMessageAsJson(result);
        } catch(Exception error) {
            Post(new {op="photoError",message=error.Message});
        }
    }
    void ShowControls() {
        if (wanted) { Off(); return; }
        preview.Show();
        preview.Activate();
    }
    void Toggle() {
        if(!ready || exiting) return;
        if(wanted) { Off(); return; }
        wanted=true; CameraItem.Text="Turn camera off";
        tray.Text="Desktop Pet - starting camera";
        preview.Show(); Post(new {op="on"});
    }
    void SetFullscreen(bool enabled) {
        if(fullscreen == enabled) return;
        fullscreen = enabled;
        if(enabled) {
            var display = Screen.FromControl(preview);
            previousState = preview.WindowState;
            previousBounds = previousState == FormWindowState.Normal ? preview.Bounds : preview.RestoreBounds;
            Pet.Hide();
            preview.WindowState = FormWindowState.Normal;
            preview.FormBorderStyle = FormBorderStyle.None;
            preview.Bounds = display.Bounds;
        } else {
            preview.FormBorderStyle = FormBorderStyle.Sizable;
            preview.Bounds = previousBounds;
            preview.WindowState = previousState;
            Pet.Show();
        }
        Post(new {op="fullscreen", enabled});
        Web.Focus();
    }
    void Off(bool hide = true) {
        SetFullscreen(false);
        StopRecognition();
        wanted=false; CameraItem.Text="Turn camera on"; tray.Text="Desktop Pet - camera off";
        Post(new {op="off", hide=hide}); if (hide) preview.Hide();
    }
    void Fatal(string message) {
        if(exiting) return;
        if(Report!=null) Report(new Dictionary<string,object>{{"kind","failure"},{"message",message}});
        else MessageBox.Show(message,"Desktop Pet",MessageBoxButtons.OK,MessageBoxIcon.Error);
        ExitThread();
    }
    protected override void ExitThreadCore() {
        if(exiting) return;
        StopRecognition();
        exiting=true; timer.Stop(); timer.Dispose(); tray.Visible=false; tray.Dispose();
        Web.Dispose(); preview.Dispose(); if(Pet.Sprite!=null) Pet.Sprite.Dispose(); Pet.Dispose(); menu.Dispose();
        base.ExitThreadCore();
    }
}

internal static class Program {
    [System.Runtime.InteropServices.DllImport("user32.dll")] internal static extern bool SetProcessDPIAware();
    [STAThread] static void Main() {
        bool first;
        using(var instance = new System.Threading.Mutex(true,@"Local\PixelPetDesktopSession",out first)) {
            if(!first) return;
            SetProcessDPIAware();
            Application.EnableVisualStyles();
            var app = new Companion();
            app.Start(); Application.Run(app);
        }
    }
}

