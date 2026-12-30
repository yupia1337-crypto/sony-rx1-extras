# RX1 属性检查 · 0.04.04

## English

This Android app checks the standard USB properties reported by the original RX1. It reads property descriptions without downloading photos or changing the camera. For wheel controls, use the [Windows loader](../README.en.md).

Connect the camera to an Android phone via USB OTG. The app uses Chinese labels. Tap **确认是 RX1，授权并检查** (Confirm RX1, authorize and check) or **检查属性** (Check properties). Verify the device before accepting the USB permission prompt. The app compares two property lists from the same check.

On one RX1, version 0.04.04 saw five property codes. Of 27 standard properties checked, only read-only battery level matched. ISO was absent.

## 中文

在 Android 手机上用 OTG 连接相机。打开应用，确认设备后选择“确认是 RX1，授权并检查”或“检查属性”。如出现系统 USB 授权提示，请核对相机后再授权。程序对照连接前后两份清单。

原版 0.04.04 在一台 RX1 上读到 5 条属性，在检查的 27 项标准属性中仅匹配只读电池电量，未列出 ISO。程序只检查属性，背盘加载请使用电脑端工具。

## Build & test

[中文工具和环境配置](../docs/build.md) · [English SDK setup](../docs/build.en.md)

在源码根目录运行 `.\tools\build-extras.ps1 -Target android`，生成并测试安卓 APK。单独使用下方脚本时，先进入 `android` 目录。

Open this folder in Android Studio with JDK 17 and Android SDK 34. Minimum Android API 23. For the Windows scripts use JDK 17 on PATH, Android SDK platform 34, Build Tools 34.0.0, latest command-line tools and an existing standard Android debug keystore. Set `ANDROID_HOME` if your SDK is outside `%USERPROFILE%\android-sdk`.

```powershell
powershell -NoProfile -File .\build-local.ps1
powershell -NoProfile -File .\test-local.ps1
```

The scripts build a local debug APK, test synthetic camera metadata on the JVM and inspect the APK. No phone or camera is needed. The debug signing material stays on your machine.
