# Telegram Z 定向回归测试

需要 Python 3 与支持单文件源码启动的 Java 21 或更高版本：

```sh
python3 scripts/tests/test_telegram_z_storage.py
python3 scripts/tests/test_telegram_z_share.py
```

测试从当前生产源码提取方法，使用轻量 Android 替身执行目录逻辑与分享 intent 逻辑，不是重新实现方法。存储测试覆盖 14 种场景；分享/语言环境测试包含 11 个 Java 断言及生产源码 Locale.ROOT 检查。

这些测试不验证 Android 权限系统、真实 Uri 授权、界面交互、Telegram 网络协议或完整应用启动，不能替代 Gradle 编译、lint 与真机验证。
