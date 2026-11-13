from pathlib import Path
import subprocess, tempfile, sys
repo=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parents[2]
s=(repo/'app/src/main/java/org/thunderdog/challegram/telegram/TdlibManager.java').read_text()
methods=s[s.index('  public static String getTdlibDirectory (int accountId, boolean allowExternal, boolean createIfNotFound)'):s.index('  public static File getTgvoipDirectory')]
harness='''import java.io.*;
import java.nio.file.*;
class StorageHarness {
 static final String EXTERNAL_ACCOUNT_DIRECTORY_PREFIX="x_account";
 static File base;
 static class Build { static class VERSION {static int SDK_INT=30;} static class VERSION_CODES {static final int R=30;} }
 static class Environment {
  static boolean allowed=true, denied=false; static String state="mounted"; static File root;
  static final String MEDIA_MOUNTED="mounted";
  static boolean isExternalStorageManager(){if(denied)throw new SecurityException();return allowed;}
  static String getExternalStorageState(){return state;}
  static File getExternalStorageDirectory(){return root;}
 }
 static class Ctx { File ext, priv; boolean denied; File getExternalFilesDir(Object x){if(denied)throw new SecurityException();return ext;} File getFilesDir(){return priv;} }
 static final Ctx ctx=new Ctx();
 static class AppContext {static Ctx get(){return ctx;} }
 static class UI {static Ctx getContext(){return ctx;} }
 static class TD {static String normalizePath(String p){return p+"/";} }
 static class FileUtils {static boolean mkdirs(File f){return f.mkdirs()||f.isDirectory();} }
 static class Log {static void w(String s,Object...a){} }
 static class DeviceStorageError extends IllegalStateException {DeviceStorageError(String s){super(s);} DeviceStorageError(Throwable t){super(t);} }
'''+methods+'''
 static void reset() throws Exception {
  base=Files.createTempDirectory("tgz-case-").toFile();
  Environment.root=new File(base,"shared");Environment.root.mkdirs();
  Environment.allowed=true;Environment.denied=false;Environment.state="mounted";Build.VERSION.SDK_INT=30;
  ctx.ext=new File(base,"external");ctx.priv=new File(base,"private");ctx.priv.mkdirs();ctx.denied=false;
 }
 static void eq(String got,File expected){if(!got.equals(expected.getPath()+"/"))throw new AssertionError(got+" != "+expected);}
 static void check(boolean v){if(!v)throw new AssertionError();}
 static void clean() throws Exception {try(var paths=Files.walk(base.toPath())){paths.sorted(java.util.Comparator.reverseOrder()).forEach(p->{try{Files.delete(p);}catch(IOException e){throw new RuntimeException(e);}});}}
 public static void main(String[]a)throws Exception {
  reset();File z=new File(Environment.root,"TelegramZ");eq(getTdlibDirectory(0,true,true),z);check(new File(z,".nomedia").isFile());eq(getTdlibDirectory(2,true,true),new File(z,"x_account2"));check(new File(z,"x_account2/.nomedia").isFile());clean();
  reset();Environment.allowed=false;eq(getTdlibDirectory(1,true,true),new File(ctx.ext,"x_account1"));check(!new File(Environment.root,"TelegramZ").exists());clean();
  reset();Environment.allowed=false;ctx.ext=null;eq(getTdlibDirectory(3,true,true),new File(ctx.priv,"tdlib3"));clean();
  reset();Environment.denied=true;ctx.denied=true;eq(getTdlibDirectory(0,true,true),new File(ctx.priv,"tdlib"));clean();
  reset();Environment.state="unmounted";eq(getTdlibDirectory(0,true,true),ctx.ext);check(!new File(Environment.root,"TelegramZ").exists());clean();
  reset();new File(Environment.root,"TelegramZ").createNewFile();eq(getTdlibDirectory(0,true,true),ctx.ext);clean();
  reset();z=new File(Environment.root,"TelegramZ");z.mkdirs();new File(z,"x_account2").createNewFile();eq(getTdlibDirectory(2,true,true),new File(ctx.ext,"x_account2"));clean();
  reset();check(getTdlibDirectory(0,true,false)==null);check(!ctx.ext.exists());check(!new File(Environment.root,"TelegramZ").exists());clean();
  reset();z=new File(Environment.root,"TelegramZ");z.mkdirs();eq(getTdlibDirectory(0,true,false),z);check(z.list().length==0);check(getTdlibDirectory(1,true,false)==null);check(z.list().length==0);clean();
  reset();Environment.denied=true;ctx.denied=true;eq(getTdlibDirectory(2,false,true),new File(ctx.priv,"tdlib2"));check(!new File(Environment.root,"TelegramZ").exists());clean();
  reset();Environment.allowed=false;Build.VERSION.SDK_INT=29;eq(getTdlibDirectory(0,true,true),new File(Environment.root,"TelegramZ"));clean();
  reset();Environment.root=null;eq(getTdlibDirectory(0,true,true),ctx.ext);clean();
  reset();Environment.allowed=false;ctx.ext.createNewFile();eq(getTdlibDirectory(0,true,true),new File(ctx.priv,"tdlib"));clean();
  reset();check(getTdlibDirectory(4,false,false)==null);check(!new File(ctx.priv,"tdlib4").exists());clean();
  System.out.println("PASS: 14 storage scenarios using extracted production methods");
 }
}
'''
with tempfile.TemporaryDirectory(prefix='tgz-java-test-') as tmp:
 p=Path(tmp)/'StorageHarness.java';p.write_text(harness)
 subprocess.run(['java',str(p)],check=True)
