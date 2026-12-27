package app.paperprep.practice;

import android.app.Activity;
import android.content.Intent;
import android.graphics.Color;
import android.net.Uri;
import android.os.Bundle;
import android.view.WindowInsets;
import android.webkit.*;
import android.widget.Toast;
import android.widget.FrameLayout;
import java.io.*;
import java.util.Collections;
import java.nio.charset.StandardCharsets;

/** Local-only WebView. No Internet or broad storage permissions. */
public final class MainActivity extends Activity {
    private static final String ROOT="https://appassets.androidplatform.net/";
    private WebView web;
    private ValueCallback<Uri[]> pending;
    private String export;

    @Override protected void onCreate(Bundle state){
        super.onCreate(state);
        web=new WebView(this);
        web.setBackgroundColor(Color.WHITE);
        FrameLayout container=new FrameLayout(this);
        container.addView(web);
        setContentView(container);
        if(android.os.Build.VERSION.SDK_INT>=35){
            container.setOnApplyWindowInsetsListener((v,insets)->{
                android.graphics.Insets pad=insets.getInsets(WindowInsets.Type.systemBars()|WindowInsets.Type.displayCutout());
                v.setPadding(pad.left,pad.top,pad.right,pad.bottom);
                return insets;
            });
        }
        WebSettings s=web.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);
        s.setAllowFileAccess(false);
        s.setAllowContentAccess(false);
        s.setSupportMultipleWindows(false);
        s.setMixedContentMode(WebSettings.MIXED_CONTENT_NEVER_ALLOW);
        web.setWebViewClient(new WebViewClient(){
            @Override public boolean shouldOverrideUrlLoading(WebView v,WebResourceRequest request){
                return true;
            }
            @Override public WebResourceResponse shouldInterceptRequest(WebView v,WebResourceRequest request){
                Uri uri=request.getUrl();
                if(uri.toString().startsWith(ROOT)&&"GET".equals(request.getMethod())){
                    String path=uri.getPath().substring(1);
                    if(path.isEmpty())path="index.html";
                    if(!path.contains("..")&&!path.contains("\\")){
                        try{
                            String type=mime(path);
                            return new WebResourceResponse(type,type.startsWith("text/")?"UTF-8":null,getAssets().open(path));
                        }catch(IOException ignored){}
                    }
                }
                return new WebResourceResponse("text/plain","UTF-8",404,"Missing",Collections.emptyMap(),new ByteArrayInputStream(new byte[0]));
            }
        });
        web.setWebChromeClient(new WebChromeClient(){
            @Override public boolean onShowFileChooser(WebView view,ValueCallback<Uri[]> callback,FileChooserParams params){
                if(pending!=null)pending.onReceiveValue(null);
                pending=callback;
                Intent pick=new Intent(Intent.ACTION_OPEN_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE).setType("*/*");
                try{startActivityForResult(pick,1);}
                catch(Exception e){pending=null;callback.onReceiveValue(null);notice("File picker unavailable");}
                return true;
            }
        });
        web.addJavascriptInterface(new BackupBridge(),"PaperPrepFiles");
        web.loadUrl(ROOT);
    }
    private static String mime(String name){
        if(name.endsWith(".js")||name.endsWith(".mjs"))return "text/javascript";
        if(name.endsWith(".wasm"))return "application/wasm";
        if(name.endsWith(".css"))return "text/css";
        if(name.endsWith(".html"))return "text/html";
        if(name.endsWith(".svg"))return "image/svg+xml";
        if(name.endsWith(".woff2"))return "font/woff2";
        if(name.endsWith(".json"))return "application/json";
        if(name.endsWith(".txt")||name.endsWith(".py"))return "text/plain";
        return "application/octet-stream";
    }
    private void notice(String text){Toast.makeText(this,text,Toast.LENGTH_LONG).show();}
    public final class BackupBridge {
        @JavascriptInterface public void save(String encrypted){
            runOnUiThread(()->{
                if(export!=null||!encrypted.startsWith("{\"format\":\"paperprep-1\""))return;
                export=encrypted;
                Intent save=new Intent(Intent.ACTION_CREATE_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE)
                    .setType("application/octet-stream").putExtra(Intent.EXTRA_TITLE,"PaperPrep.paperprep");
                try{startActivityForResult(save,2);}
                catch(Exception e){export=null;notice("Cannot open save dialog");}
            });
        }
    }
    @Override protected void onActivityResult(int code,int result,Intent data){
        super.onActivityResult(code,result,data);
        Uri uri=result==RESULT_OK&&data!=null?data.getData():null;
        if(uri!=null&&!"content".equals(uri.getScheme()))uri=null;
        if(code==1&&pending!=null){
            pending.onReceiveValue(uri==null?null:new Uri[]{uri});
            pending=null;
        }
        if(code==2&&export!=null){
            final String content=export;
            final Uri dest=uri;
            export=null;
            if(dest!=null)new Thread(()->{
                try(OutputStream out=getContentResolver().openOutputStream(dest,"wt")){
                    out.write(content.getBytes(StandardCharsets.UTF_8));
                }catch(Exception e){runOnUiThread(()->notice("Could not save backup"));return;}
                runOnUiThread(()->notice("Backup saved"));
            }).start();
        }
    }
    @Override public void onBackPressed(){
        web.evaluateJavascript("typeof androidBack==='function' && androidBack()",v->{
            if(!"true".equals(v)) moveTaskToBack(true);
        });
    }
    @Override protected void onPause(){
        web.evaluateJavascript("typeof flushAccount==='function' && void flushAccount()",null);
        super.onPause();
    }
    @Override protected void onDestroy(){
        web.destroy();
        super.onDestroy();
    }
}
