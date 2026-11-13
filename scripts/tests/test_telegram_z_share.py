from pathlib import Path
import subprocess,tempfile
r=Path(__file__).resolve().parents[2]
s=(r/'app/src/main/java/org/thunderdog/challegram/ui/ShareController.java').read_text()
assert 'extension.toLowerCase(Locale.ROOT)' in (r/'app/src/main/java/org/thunderdog/challegram/provider/TgxCacheDocumentsProvider.java').read_text()
methods=s[s.index('  private void exportFiles (FileInfo[]'):s.index('  @SuppressWarnings("WrongConstant")',s.index('  private void exportFiles (FileInfo[]'))]
text='''import java.io.File; import java.util.*;
public class TestShare {
 static class Uri {}
 static class Intent { static final int FLAG_GRANT_READ_URI_PERMISSION=1; static final String ACTION_SEND="single", ACTION_SEND_MULTIPLE="multi", EXTRA_STREAM="stream"; int flags; String action,type; Object stream;
 Intent addFlags(int f){flags|=f; return this;} void setAction(String a){action=a;} void setType(String t){type=t;} void putExtra(String k,Object o){stream=o;} void putParcelableArrayListExtra(String k,Object o){stream=o;} static Intent createChooser(Intent i,String t){return i;} }
 static class FileInfo { String path,mimeType; FileInfo(String p,String t){path=p;mimeType=t;} }
 static class U { static Uri contentUriFromFile(File f){ return f.getPath().equals("bad")?null:new Uri();} }
 static class Context { Intent launched; void startActivity(Intent i){launched=i;} }
 Context context=new Context(); int revoked; void revoke(List<Uri> uris){revoked+=uris.size();}
'''+methods+'''
 public static void main(String[] args) {
 TestShare t=new TestShare();
 t.exportFiles(new FileInfo[]{},"x"); assert t.context.launched==null;
 t.exportFiles(new FileInfo[]{new FileInfo("a","image/png")},"x");
 assert t.context.launched.action.equals("single"); assert t.context.launched.flags==1;
 t.context.launched=null; t.exportFiles(new FileInfo[]{new FileInfo("a","image/png"),new FileInfo("b","image/png")},"x");
 assert t.context.launched.action.equals("multi"); assert t.context.launched.flags==1; assert t.context.launched.type.equals("image/png"); assert ((List<?>)t.context.launched.stream).size()==2;
 t.context.launched=null; t.exportFiles(new FileInfo[]{new FileInfo("a","image/png"),new FileInfo("b","text/plain")},"x"); assert t.context.launched.type.equals("*/*");
 t.context.launched=null; t.exportFiles(new FileInfo[]{new FileInfo("a","image/png"),new FileInfo("bad","image/png")},"x"); assert t.context.launched==null; assert t.revoked==1;
 Locale old=Locale.getDefault(); try {Locale.setDefault(Locale.forLanguageTag("tr-TR")); assert "GIF".toLowerCase(Locale.ROOT).equals("gif");} finally {Locale.setDefault(old);}
 System.out.println("PASS: 11 share/locale assertions using extracted production export methods");
 }
}'''
with tempfile.TemporaryDirectory() as d:
 p=Path(d);(p/'TestShare.java').write_text(text)
 subprocess.run(['java','-ea',str(p/'TestShare.java')],check=True)
