你正在修改开源 Android 项目 `TGX-Android/Telegram-X`，仓库地址：https://github.com/TGX-Android/Telegram-X。

用户母语是简体中文。除功能代码、系统 API、第三方库名称、协议字段、配置键名、包名、命名空间、英文日志、专业术语、技能名称等必须保持原文的内容外，所有对外可见内容均使用简体中文。

## 当前上游结构说明（2026-12-06，1837 Beta）

当前源代码合并了上游 1837 Beta（`65d87dec04e77f9fe7307e9e7c3bb37c5cbb9364`），保留 1829 定制基线 `25cb0cc7a3464a68db65700228d0072424d73f0e`。当前工具链配置为 JDK 25、Gradle 9.9.3、AGP 9.5.3、Rust 1.99.1、NDK 30.0.16248370、SDK android-37.2、Build Tools 37.0.0、CMake 3.22.1。以下命令依据当前源码结构编写，尚未完成 1837 的完整构建验证；不可声称已生成 1837 APK。14 个存储场景、11 个分享/语言环境断言已通过定向测试。

ABI flavor 已由 `Extensions.findAbiFilters` 全局过滤器取代，通过 `tgx-module` 同时约束原生库。`app.languages`、`app.output_version_code`、`app.disable_push` 在 `AppConfigurationSource` 解析。不要恢复已删除的 `ConfigurationPlugin`、`BaseTask`、`GitVersionValueSource`。语言更新任务现为 `fetchLocalizedStrings`，无需为构建跳过验证任务。完整说明见 `docs/TELEGRAM_Z_CUSTOMIZATIONS.md`。

历史代码片段仅供理解原始需求；当前生产源码以及本节和恢复手册优先。不要直接把旧实现覆盖到新版本。

## 二次开发恢复手册

核心二次开发内容与后续同步上游 `main` 后的恢复步骤，记录在：

```text
docs/TELEGRAM_Z_CUSTOMIZATIONS.md
```

## 轻量仓库同步 main

如果日常开发使用 `G:\TelegramZ-light` 这种 partial/shallow clone，后续远端 `main` 有更新时，不要只抓取 `main` 的最后 1 条提交；否则 Git 可能看不到它与当前分支共同祖先之间的父提交链。

推荐同步流程：

```powershell
git fetch --filter=blob:none --no-tags --deepen=200 origin main
git merge origin/main
```

如果提示历史太浅、找不到共同祖先，或 merge 失败原因指向 shallow history，再按需加深：

```powershell
git fetch --filter=blob:none --no-tags --deepen=500 origin main
git merge origin/main
```

同步前后建议检查共同祖先：

```powershell
git merge-base HEAD origin/main
```

## 最终目标

通过源码级修改，将 TDLib 外部媒体缓存目录固定迁移到：

```text
/sdcard/TelegramZ/
```

常见 TDLib 媒体缓存子目录包括：

```text
animations
documents
music
photos
videos
voice
video_notes
temp
```

多账号目录继续使用 TDLib/Telegram X 现有规则：

```text
/sdcard/TelegramZ/x_account1/
/sdcard/TelegramZ/x_account2/
```

只迁移 TDLib 的 `filesDirectory`。`databaseDirectory` 必须继续保留在应用内部私有目录，不允许迁到 `/sdcard/TelegramZ`。

## TDLib 目录修改方法

### 1. 启用所有文件访问权限

在 `app/src/main/AndroidManifest.xml` 中声明：

```xml
<uses-permission android:name="android.permission.MANAGE_EXTERNAL_STORAGE"
  tools:ignore="ScopedStorage" />
```

### 2. 修改 TdlibManager

修改文件：

```text
app/src/main/java/org/thunderdog/challegram/telegram/TdlibManager.java
```

`getTdlibDirectory(int accountId, boolean allowExternal, boolean createIfNotFound)` 的最终行为：

- `allowExternal == true` 时使用 `/sdcard/TelegramZ`。
- Android 11+ 必须满足 `Environment.isExternalStorageManager()`。
- 根目录创建后写入 `.nomedia`。
- 多账号目录使用 `x_account{accountId}`，账号目录内也写入 `.nomedia`。
- `allowExternal == false` 时保持原内部数据库目录逻辑。
- 当没有 all-files access 时保留原有 fallback，防止 TDLib 初始化失败。

参考实现：

```java
public static String getTdlibDirectory (int accountId, boolean allowExternal, boolean createIfNotFound) {
  File file = allowExternal ? getTelegramZDirectory() : null;
  if (file != null) {
    try {
      File externalStorageDirectory = Environment.getExternalStorageDirectory();
      if (externalStorageDirectory != null && file.getAbsolutePath().startsWith(externalStorageDirectory.getAbsolutePath())) {
        String state = Environment.getExternalStorageState();
        if (!Environment.MEDIA_MOUNTED.equals(state)) {
          file = null;
        }
      }
    } catch (Throwable t) {
      t.printStackTrace();
    }
  }
  if (file != null) {
    try {
      if (!FileUtils.createDirectory(file) || !file.canWrite()) {
        file = null;
      } else {
        createNoMediaFile(file);
      }
    } catch (SecurityException e) {
      e.printStackTrace();
      file = null;
    }
  }
  if (file == null && allowExternal) {
    file = UI.getAppContext().getExternalFilesDir(null);
    if (file != null) {
      try {
        if (!FileUtils.createDirectory(file) || !file.canWrite()) {
          file = null;
        }
      } catch (SecurityException e) {
        e.printStackTrace();
        file = null;
      }
    }
  }
  if (file != null) {
    if (accountId != 0) {
      file = new File(file, "x_account" + accountId);
      if (!file.exists()) {
        if (createIfNotFound) {
          if (!FileUtils.mkdirs(file))
            throw new DeviceStorageError("Could not create external working directory: " + file.getPath());
        } else {
          return null;
        }
      }
      createNoMediaFile(file);
    }
  } else {
    if (allowExternal && !createIfNotFound)
      return null;
    file = new File(UI.getContext().getFilesDir(), accountId != 0 ? "tdlib" + accountId : "tdlib");
    if (!file.exists()) {
      if (createIfNotFound) {
        if (!FileUtils.mkdirs(file))
          throw new DeviceStorageError("Cannot create working directory: " + file.getPath());
      } else {
        return null;
      }
    }
  }
  return TD.normalizePath(file.getPath());
}

private static File getTelegramZDirectory () {
  if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.R && !Environment.isExternalStorageManager()) {
    return null;
  }
  File externalStorageDirectory = Environment.getExternalStorageDirectory();
  return externalStorageDirectory != null ? new File(externalStorageDirectory, "TelegramZ") : null;
}

private static void createNoMediaFile (File directory) {
  try {
    File noMedia = new File(directory, ".nomedia");
    if (!noMedia.exists()) {
      noMedia.createNewFile();
    }
  } catch (Throwable t) {
    Log.w("Cannot create .nomedia file in %s", directory);
  }
}
```

### 3. 保持 Tdlib.java 参数赋值

`app/src/main/java/org/thunderdog/challegram/telegram/Tdlib.java` 中保持：

```java
parameters.databaseDirectory = TdlibManager.getTdlibDirectory(accountId, false);
parameters.filesDirectory = TdlibManager.getTdlibDirectory(accountId, !isService);
```

## 权限授权与真机验证

安装新版后必须授予 all-files access。ADB 命令：

```powershell
adb shell appops set --uid app.jony.tgz MANAGE_EXTERNAL_STORAGE allow
adb shell appops get --uid app.jony.tgz MANAGE_EXTERNAL_STORAGE
adb shell am force-stop app.jony.tgz
adb shell am start -n app.jony.tgz/org.thunderdog.challegram.MainActivity
```

期望授权状态：

```text
Uid mode: MANAGE_EXTERNAL_STORAGE: allow
```

验证 TDLib 媒体目录：

```powershell
adb shell find /sdcard/TelegramZ -maxdepth 2 -print
adb shell ls -la /sdcard/TelegramZ
adb shell ls -la /sdcard/TelegramZ/photos
adb shell ls -la /sdcard/TelegramZ/temp
```

成功状态：

```text
/sdcard/TelegramZ/.nomedia
/sdcard/TelegramZ/photos/.nomedia
/sdcard/TelegramZ/temp/.nomedia
/sdcard/TelegramZ/x_account1/.nomedia
/sdcard/TelegramZ/photos/<tdlib media files>
```

## 构建配置与验证（1837，待完整构建确认）

本机安装 JDK 25，并按 `version.properties` 安装 Android SDK/NDK/CMake/Rust；使用仓库 Gradle wrapper。保留原签名文件，签名材料和 `local.properties` 不得提交。以下路径按实际机器填写：

```properties
sdk.dir=<SDK目录>
rust.dir=<Rustup目录>
app.id=app.jony.tgz
app.name=Telegram Z
app.abis=arm64
app.languages=en,zh-hans
app.output_version_code=1789000
app.disable_push=true
keystore.file=<本机签名属性文件路径>
```

`app.disable_push=true` 禁用 Firebase Messaging，不需要匹配的 Firebase JSON；不跳过 `validateApiTokens`。Firebase SMS 登录与消息推送不是同一功能，登录仍需独立验证。实际 API 配置不得公开。

```sh
git submodule update --init --recursive
git -C tdlib lfs pull
git submodule status --recursive
python3 scripts/tests/test_telegram_z_storage.py
python3 scripts/tests/test_telegram_z_share.py
./gradlew :app:externalNativeBuildLatestRelease -Pabi=arm64 --console=plain
./gradlew :app:assembleLatestRelease -Pabi=arm64 --console=plain
./gradlew :app:lintLatestRelease -Pabi=arm64 --console=plain
```

Windows 使用 `gradlew.bat`；确认依赖已缓存后才使用 `--offline`。单独编译原生库、打包、lint 降低内存争用。递归子模块必须与 gitlink 一致；TDLib 的 arm64 LFS 文件必须是实际二进制而非指针。通过构建日志确认只编译 arm64，通过 APK 内容确认 ABI。旧版 `assembleLatestArm64Release` 和 `-x updateLanguages` 命令不适用。

验证实际生成 APK（以下变量按真实路径设置）：

```sh
apksigner verify --verbose --print-certs "$APK"
aapt dump badging "$APK"
zipalign -c -P 16 -v 4 "$APK"
sha256sum "$APK"
```

期望包名 `app.jony.tgz`、versionCode 1789000、arm64-v8a、Android 13+、英文及简体中文、原签名证书；同时检查合并 Manifest 中 Firebase Messaging 组件被禁用。以真实 APK 结果为准，不能以源码推断代替实测。安装和升级、帐号/媒体/通话/登录须在独立测试设备验证；不得卸载、清除用户主安装数据。
