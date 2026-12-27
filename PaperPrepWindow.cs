using System;
using System.Drawing;
using System.IO;
using System.Runtime.InteropServices;
using System.Windows.Forms;
using Microsoft.Web.WebView2.Core;
using Microsoft.Web.WebView2.WinForms;

sealed class PaperPrepWindow : Form {
    [DllImport("user32.dll")] static extern bool SetProcessDPIAware();
    [DllImport("shell32.dll")] static extern int SetCurrentProcessExplicitAppUserModelID(string id);
    const string Root="http://127.0.0.1:5055/";
    readonly WebView2 view=new WebView2();
    bool closing, ready, full;
    Rectangle previous;
    FormWindowState previousState;

    [STAThread] static void Main() {
        SetProcessDPIAware();
        SetCurrentProcessExplicitAppUserModelID("PaperPrep.Desktop");
        Application.EnableVisualStyles();
        Application.Run(new PaperPrepWindow());
    }
    PaperPrepWindow() {
        Text="PaperPrep";
        Icon=Icon.ExtractAssociatedIcon(Application.ExecutablePath);
        StartPosition=FormStartPosition.CenterScreen;
        MinimumSize=new Size(650,480);
        Size=new Size(1280,850);
        WindowState=FormWindowState.Maximized;
        view.Dock=DockStyle.Fill;
        Controls.Add(view);
        Shown+=Initialize;
        FormClosing+=BeforeClose;
    }
    async void Initialize(object sender,EventArgs args) {
        try {
            var folder=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),"PaperPrep","WebView2");
            var env=await CoreWebView2Environment.CreateAsync(null,folder);
            await view.EnsureCoreWebView2Async(env);
            var core=view.CoreWebView2;
            core.Settings.AreBrowserAcceleratorKeysEnabled=false;
            core.Settings.AreDefaultContextMenusEnabled=false;
            core.Settings.AreDevToolsEnabled=false;
            core.NavigationStarting+=(s,e)=>{e.Cancel=e.Uri!=Root;};
            core.NewWindowRequested+=(s,e)=>{
                e.Handled=true;
                if(e.Uri.StartsWith("https://console.cloud.google.com/"))
                    System.Diagnostics.Process.Start(e.Uri);
            };
            core.ContainsFullScreenElementChanged+=(s,e)=>SetFullScreen(core.ContainsFullScreenElement);
            core.NavigationCompleted+=(s,e)=>{ready=e.IsSuccess;view.Focus();};
            core.WebMessageReceived+=(s,e)=>{
                if(e.Source!=Root)return;
                switch(e.TryGetWebMessageAsString()){
                    case "saved": ready=false; Close(); break;
                    case "pending": closing=false; break;
                }
            };
            string key=Environment.GetEnvironmentVariable("PP_SESSION");
            await core.AddScriptToExecuteOnDocumentCreatedAsync("if(location.href==='"+Root+"')window.desktopSession='"+key+"';");
            core.Navigate(Root);
        } catch(Exception ex) {
            MessageBox.Show("PaperPrep needs the Microsoft Edge WebView2 Runtime. Install or repair it and try again.\n"+ex.Message,Text);
            Close();
        }
    }
    void SetFullScreen(bool enabled) {
        if(full==enabled)return;
        full=enabled;
        if(full){
            var screen=Screen.FromControl(this);
            previousState=WindowState;
            previous=WindowState==FormWindowState.Normal?Bounds:RestoreBounds;
            WindowState=FormWindowState.Normal;
            FormBorderStyle=FormBorderStyle.None;
            Bounds=screen.Bounds;
        } else {
            FormBorderStyle=FormBorderStyle.Sizable;
            Bounds=previous;
            WindowState=previousState;
        }
    }
    async void BeforeClose(object sender,FormClosingEventArgs e) {
        if(!ready || e.CloseReason!=CloseReason.UserClosing)return;
        e.Cancel=true;
        if(closing)return;
        closing=true;
        try {
            var result=await view.ExecuteScriptAsync("typeof desktopClose==='function' && (desktopClose(),true)");
            if(result=="true")return;
        }catch(Exception){}
        closing=false;
        if(MessageBox.Show("PaperPrep could not confirm the save. Close anyway?",Text,MessageBoxButtons.YesNo)==DialogResult.Yes){
            ready=false; Close();
        }
    }
}
