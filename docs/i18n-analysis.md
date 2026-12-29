# 界面调研与设计

工作区起初为空。基线为 g0aty/SickoMenu main 5dbb1ae（v5.2）。通过 git merge-base 确认 isHuaMouRen/SickoMenu-chinese 735c6c4 与上游最近共同提交为 578fbd0（v5.1.1）。git diff v5.1.1 reference/head 涉及 22 文件、937 行新增、1196 行删除。参考版直接替换菜单和标签页文字、调整工程与状态代码、把 Arial 换成微软雅黑。只采纳相同调用位置、英文匹配、格式一致的译文候选，保留原作者 HuaMouRen 署名，不移植构建和业务改动。

两个版本 LICENSE 相同，均为 GNU GPL v3。分发衍生版本时保留版权、许可及修改说明和日期，按 GPL 提供相应源码及构建材料，保留第三方声明。系统字体只在本机读取，不打包。修改范围为本地化与维护工具（2026-12-29）。

## 界面清单

- SickoMenu.sln 和 vcxproj 为 MSBuild x64、v143、C++20，四种配置均有 /utf-8。已有 nlohmann JSON、资源脚本及 Dear ImGui 1.79，原 build.yml 负责手动及发布构建。
- gui/menu.cpp 包括侧栏、搜索索引、确认弹窗。13 个 gui/tabs 页面包含静态标签、格式串、动态组合、输入提示、下拉选项和帮助文字。gui/gui-helpers.cpp 负责开关、动画按钮、列表、滑块、快捷键及加粗文字。搜索的分类和子组使用英文比较，必须保留。
- gui/console、replay、esp、radar、Renderer、RenderCmd 和 events/*Event.cpp 涉及窗口、回放事件、绘图及运行时名字。gui/toasts 展示由 hooks、user 等产生的通知。user/main.cpp 有启动前宽字符消息框。user/state、utility、keybinds、appdata 还含枚举名、键名、配置和游戏数据。动态拼接、跨函数数据、绘图、宽字符和共享游戏字段需单独判断，禁止对玩家输入、协议、路径、日志做全局查表。扫描报告按文件和行记录自动识别范围，不代表全部动态路径。
- hooks/DirectX.cpp 在 dpiChanged 时重建字体，原 Arial 请求 U+0020–FFFF 但字体不含完整中文，原范围遍历还会读取终止符后一项。参考版整套 TTC 会增加图集负担。保留 Arial，合并系统中文字体的实际资源字形，缺字体禁用中文。菜单有固定 100/500 DPI 单位区域和大量 SameLine，需要短译及实机复核。
- hooks/InnerNetClient.cpp 注释有单个 CP1252 项目符号，转换为 UTF-8。其余扫描的四个目录 cpp 可解码。

## 方案

直接翻译字面量使上游冲突频繁且改变 ID。改 ImGui 底层会误译用户数据且格式化后难以匹配。采用英文原文键，免维护第二套标识符。自定义控件在展示边界查表，原生控件与格式串由限定参数扫描器标记。两种语言使用同一 ### 后缀，保留已有 ### 及 ## 区分信息。原文修改按新增和废弃处理，位置仅提示人工复核。资源嵌入 Windows RCDATA，配置沿用 State，避免工作目录依赖和逐帧读取。机器翻译只处理缺项，工作流用基线工具读取合并结果，禁止执行上游代码。
