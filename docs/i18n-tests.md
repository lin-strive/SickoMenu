# 国际化验收记录

基线 g0aty/SickoMenu v5.2，Windows x64、MSBuild 18.10、v143、Python 3.12。未启动游戏，未运行 DLL 入口，未调用外部翻译服务。以下为本地实测。

|项目|结果|
|---|---|
|Release 与 Release_Version x64|MSBuild 项目构建退出码 0，资源随 DLL 编译|
|离线扫描|35 个文件，1,252 个位置，1,067 个唯一词条，严格检查无缺失。包含保留原文的作者名和缩写。该比例只衡量已扫描静态项|
|原生切换|从生成物只读加载 RCDATA，逐项测试英文、中文、ID 哈希和未知键回退。三种字号均通过|
|字体|随项目 ImGui 1.79 和本机 Arial、微软雅黑生成 14/21/28 px 图集，分别为 1024×1024、1024×2048、2048×2048。程序检查全部译文非 ASCII 字形，未发现缺字|
|控件状态|每个字号连续创建英、中、英三帧，语言控件 ID、关联状态保持一致。检查语言控件右边界及主要侧栏标签宽度|
|增量与失败处理|五组 unittest 通过。临时源码模拟取消改为返回、新增计数、撤回旧键。模拟接口仅收到新增缺译，人工值保留。验证中断重试、已完成批次复用、重复运行、默认回退、严格失败、无效占位符、重复键和注释过滤|
|GitHub Actions|本地 PyYAML 解析及五段 bash -n 语法检查通过。未在 GitHub 运行任务或创建 PR|
|变更范围|git diff --check 通过。审阅改动涉及显示、字体、配置、资源、UTF-8 注释和维护工具。未调整 RPC、游戏规则或底层运行流程。未做游戏内业务回归|

## 复现原生检查

在 x64 VS 开发者命令提示符按维护指南生成 Release 后执行以下命令，测试程序以数据文件模式读取 DLL。

```bat
cl /nologo /utf-8 /EHsc /std:c++20 /I. /Iincludes /Fo:x64\ /Fe:x64\i18n-test.exe tests\i18n_native.cpp i18n\Localization.cpp includes\imgui\imgui.cpp includes\imgui\imgui_draw.cpp includes\imgui\imgui_widgets.cpp user32.lib imm32.lib
x64\i18n-test.exe
x64\i18n-test.exe x64\Release_Version\version.dll
```

## 尚需人工验证

- 真实菜单内点击切换、重启读回当前配置、切换不同配置、中文输入与搜索。未验证配置不可写、宋体回退和无中文字体机器。
- 未逐屏确认长标签、同排控件、动态通知、中文名字及极端缩放。原生测试验证字形与部分尺寸，无法判定所有译法和视觉效果。需在目标环境逐页检查，不将静态覆盖率视为整套 UI 的翻译率。
- 启动前系统对话框、部分运行时组合、共享枚举、部分下拉值、绘图与游戏内文本可能仍为英文。未测试 Debug 和 Debug_Version 变体、真实收费接口、远端合并冲突处理和 GitHub 权限。
