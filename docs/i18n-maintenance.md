# 简体中文维护指南

## 使用与构建

首次使用默认英文。在 Settings → General → Language 选择简体中文，下一帧生效。中文路径为设置 → 常规 → 语言。沿用当前配置的 SickoMenu/sicko-config/<配置名>.json 中的 ChineseUI 布尔值，旧配置缺项时使用英文。配置文件须可写。

在带 v143 和 Windows SDK 的 x64 VS 开发人员命令提示符下，从仓库根目录执行以下命令。维护脚本使用 Python 3.10+ 标准库，普通 C++ 构建不需要 Python。

```bat
python scripts/validate_translations.py --strict
MSBuild SickoMenu.vcxproj /p:Configuration=Release /p:Platform=x64 /p:PlatformToolset=v143
MSBuild SickoMenu.vcxproj /p:Configuration=Release_Version /p:Platform=x64 /p:PlatformToolset=v143
```

英文原文直接保留在调用处。locales/en-US.json 是源文清单，zh-CN.json 通过 resources/resource_data.rc 的 61001 RCDATA 嵌入，修改后重新构建。无需在运行目录放 JSON。模块首次加载后只查内存，指针来自不可变字符串表或调用方。DPI 变化时在原字体重建位置合并微软雅黑，缺文件时尝试宋体。未打包字体。出现 Chinese unavailable 时检查系统中文字体、资源和字形覆盖，重新启动。当前 ImGui 仅接受 BMP，避免 emoji。新增译文应简短，保留专有名词。

## 日常操作

```bat
python scripts/extract_strings.py
python scripts/sync_translations.py --dry-run
python scripts/sync_translations.py --mark
python scripts/validate_translations.py
python -m unittest discover -s tests -v
git diff --check
```

- 单独扫描写入本地 i18n-scan.json，保留上次已同步位置供比较。dry-run 仅打印统计，和 --ai 合用也不会联网或写文件。
- --mark 会在 gui 和 events 的已知 UI 调用中为直接字面量加上查表函数。务必检查 git diff。自定义开关、分组、动画按钮、列表标题和静态通知在显示边界查表。普通同步不改 C++。新增控件类型需更新 scripts/extract_strings.py 的白名单和参数位置。
- locales/sites.json 按原文列出每个文件与行号。英文改写视作删除旧键并新增键。同一行的替换列为疑似改写，行移动会漏报或误报，不能直接继承旧译。废弃译文保留在 obsolete.json，原文重现时优先恢复。i18n-report.md 记录最近一次同步差异，再次运行会刷新它。提交四个 JSON 和 upstream.txt，勿提交本地报告和缓存。
- 只在 zh-CN.json 编辑有效译文。新增缺项允许英文回退，--strict 还会拒绝缺词和未标记的直接 UI 参数。校验检查重复键、UTF-8、转义符、格式参数顺序、换行和 ## 后缀。避免改变 %s、%zu、%.2f、%%、{} 等。显示百分号的 printf 格式用 %%。
- 显示普通文本使用 i18n::Tr("Example")，控件使用 i18n::Label("Example##section")。两种语言使用相同的 ### 后缀。不要把译文用于比较、配置、网络消息或玩家数据。不要用运行时译文替代 std::format 的编译期格式参数。动态文案需在展示处拆分或单独设计安全格式化，注意不要把用户文本当作 printf 格式。
- 索引器只解析限定位置的单个普通 C++ 字符串。跨函数枚举、条件表达式、宏、宽字符串、运行时拼接与绘图需人工复核。英文同词异义可在控件上增加不同的 ## 后缀。搜索保留英文路由，中文匹配依赖英文索引与词条一致。

## 可选机器翻译

默认离线，无需任何凭据。经费用授权后，在本地通过安全的进程环境注入 OPENAI_BASE_URL（含版本前缀，脚本会追加 /chat/completions）、OPENAI_MODEL 和 OPENAI_API_KEY。仅支持 HTTPS 或本地回环 HTTP，不跟随重定向。不要把密钥写入文件、命令历史或日志。

```bat
python scripts/sync_translations.py --mark --ai --dry-run
python scripts/sync_translations.py --mark --ai --batch-size 20
python scripts/validate_translations.py --strict
```

只把缺译英文词条数组和翻译指令交给模型。已有人工值优先，历史和本地缓存其次。每批最多尝试三次，要求返回同键 JSON 对象，格式不符整批重试。已完成批次在 locales/.translation-cache.json 中，失败后原命令重跑。缓存仅本机有效，GitHub 临时运行器销毁后不保留；重新触发可能重新计费。需重新翻译时优先手工修改，若主动移除旧值还需检查该键的历史和缓存。

## GitHub 自动同步

将维护分支放入自己的仓库并设为默认分支后，启用 Actions 及允许 Actions 创建 PR 的仓库选项，确认组织策略允许。本地 origin 应指向自己的仓库，upstream 指向原作者仓库。不要向 upstream 推送。

在 Settings → Secrets and variables → Actions 配置下表。只在明确授权后打开付费开关。

|范围|名称|用途|
|---|---|---|
|Variables|I18N_ENABLE_AI|留空或 false 为离线，true 才启用|
|Variables|OPENAI_BASE_URL|受信任的兼容地址，不含密钥|
|Variables|OPENAI_MODEL|模型标识|
|Secrets|OPENAI_API_KEY|仅翻译步骤按开关注入|
|GitHub 自动提供|GITHUB_TOKEN|查询正式版和创建同步分支及 PR，无需个人令牌|

.github/workflows/i18n.yml 每日 UTC 01:00（北京时间 09:00，调度可能延迟）或默认分支手动运行。读取最新正式 Release，与 locales/upstream.txt 比较。仅处理 v 加数字开头的标签。已包含提交、相同版本或已有分支会停止。仅同步任务获 contents 和 pull-requests 写权限。合并前复制默认分支脚本，合并后不构建、不执行上游程序。符号链接、子模块、工具和工作流等敏感路径变动会阻断。请限制默认分支和 Actions 变量修改权限。PR 中的上游代码和 AI 译文均须审核。

合并冲突时看运行日志，在干净、已保存本地工作的维护分支上手工处理。以下 PowerShell 命令中的版本从正式 Release 取得。

```powershell
$tag = Read-Host '上游正式版标签'
git fetch --no-tags upstream "refs/tags/$tag"
git switch -c "i18n/$tag"
git merge --no-ff FETCH_HEAD
```

如有冲突立即停下，逐文件核对上游调用与本地包装，解决后正常完成合并。不要强制覆盖。审核敏感文件后再执行以下步骤。

```powershell
Set-Content locales/upstream.txt $tag -Encoding ascii
python scripts/sync_translations.py --mark
python scripts/validate_translations.py --strict
python -m unittest discover -s tests -v
```

检查中文报告，补译后重新校验、构建、实测。若分支已推送但 PR 创建失败，直接从该分支补建 PR。仅人工合并，建议保留 merge commit 以便下次寻找共同祖先。无自动发布。每版需关注合并冲突、改写词条语义、动态 UI、新字体字形、DPI 布局、模型失败及权限变化。
