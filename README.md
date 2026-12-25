# mistake-collector · 错题无感归档 Skill

> 把错题照片随手甩给 AI，剩下的它自己收。不填表、不打断讲题、不绑定客户端——所有错题都汇进桌面同一个「错题桌面」。

一个极简、纯本地的 Agent Skill（`SKILL.md`），适配任何遵循 Agent Skills 规范、具备文件与命令行权限的 AI 助手：Claude Code、Codex、Kimi、WorkBuddy、QwenWork（千问办公）等。

## 为什么做这个

刷题时真正阻碍整理错题的，从来不是「不会分类」，而是「打断思路」。

大多数错题工具走的是**重型流程**：填学生姓名、选三层错因、排艾宾浩斯复习表、生成打印卷。这些适合周末坐下来专门整理错题，但不适合当你随手拍下一道题、只想顺便听一句讲解的时候——结果往往是错题留在聊天记录里，再也没被打开过。

`mistake-collector` 反着来：**先无感收进来，再慢慢看。**

- **光发图就归档**：不用先喊技能名，不用下指令。说了「错题」会收，光甩一张试卷照片也会收；说「别记」就不收。
- **不打断讲题**：你问「这题怎么做」，AI 先正常讲题，讲完只补一行：`已收进错题桌面 · 数学 · 导数单调性求参`。
- **多客户端、多窗口共用一本**：WorkBuddy、Claude Code、千问办公等窗口往同一个桌面错题本里塞，跨客户端重复发同一张图也自动去重。
- **零第三方依赖**：只用 Python 3.8+ 标准库。原图本地保存，SHA-256 去重，HTML 看板双击即开——不用起服务、不用装数据库、不用联网。
- **数据是你的**：所有图片和索引都在本地，不经过任何第三方服务器。

## 看板长什么样、能干什么

脚本每次归档都会自动重建桌面上的 `错题桌面.html`（纯离线单文件网页，原图从同目录 `images/` 读取）：

- 顶部统计：总题数、各科目题数、待复习/已掌握进度；
- 科目筛选按钮 + 状态筛选（全部 / 待复习 / 已掌握）+ 关键词搜索（搜标题、题干、笔记、标签）；
- 卡片直接展示原题照片，点击放大查看，多图同题合并为一张卡片；
- 一键切换「已掌握 / 待复习」，底部可**导出 Markdown**（按当前筛选结果导出，方便整理笔记或打印）、一键调用浏览器打印。

## 30 秒上手

### 1. 放进你的 AI 客户端技能目录

前置条件：本机有 `python`（或 `python3`，3.8+），AI 助手有执行本地命令的权限。

| 客户端 | 全局安装路径（目录名保持 `mistake-collector`） |
| --- | --- |
| WorkBuddy | `~/.workbuddy/skills/mistake-collector/` |
| Claude Code | `~/.claude/skills/mistake-collector/` |
| Codex | `~/.codex/skills/mistake-collector/` |
| 其他兼容 Agent Skills 的客户端 | 其全局或项目级 `skills/mistake-collector/` |

Windows PowerShell 示例（不用 git 也可以直接下载 ZIP 解压到对应目录）：

```powershell
git clone https://github.com/moxiaoju0131/mistake-collector.git "$env:USERPROFILE\.workbuddy\skills\mistake-collector"
```

macOS / Linux：

```bash
git clone https://github.com/moxiaoju0131/mistake-collector.git ~/.claude/skills/mistake-collector
```

装完**新开一个对话窗口**（让客户端重新扫描技能），先发一张错题照片试试。

### 2.（可选但推荐）加一句全局规则，触发更稳

主流多模态模型看到 `description` 会自动触发；若想让「光发图也收」在所有窗口几乎 100% 执行，在客户端的全局记忆/自定义指令文件里加一句：

> 任何窗口收到用户发来的错题/题目照片，只要确实是题目且用户没说「别记」，就加载 `mistake-collector` 技能归档到桌面错题本，不要等用户再叮嘱。

注意：只用记忆文件存这条**规则指针**，别把错题正文或图片列表塞进记忆工具（容量小、会截断）。

## 换个模型行不行？

- **机制不挑模型**：记忆注入、技能列表、Python 脚本都是客户端层的能力，与底层模型无关。
- **差别在两点**：模型得有**看图（多模态）能力**才能从照片判断科目和标题；模型指令遵循能力强（主力旗舰模型、推理档位别压太低）时自动归档更稳，弱模型偶尔只讲题忘收，补一句「收进错题本」即可。

## 直接命令行用（不经过 AI 也能跑）

默认归档目录为 `桌面/错题本/`（Windows 自动识别系统桌面，兼容 OneDrive 桌面重定向）。可用 `--root` 参数或环境变量 `CUOTI_HOME` 改位置（多客户端共用建议两边设同一个值，或都用默认桌面路径）。

```bash
# 初始化
python scripts/add_mistake.py --init

# 归档（同一道题的多张图一起传给 --images）
python scripts/add_mistake.py --images "a.jpg" "b.jpg" --subject "数学" --title "导数单调性求参" --note "忽略定义域端点" --tags "导数,易错"

# 给已有卡片补图或补笔记（不新建卡片）
python scripts/add_mistake.py --images "c.jpg" --card-id 20261225-230100 --note "补充第二种解法"
```

每次调用输出单行 ASCII JSON（中文自动转义，Windows GBK 终端也不会乱码）：

```json
{"ok": true, "added": ["images/xxx_a1b2.jpg"], "skipped_duplicates": [], "missing": [], "card_id": "20261225-230100", "total_cards": 12}
```

字段含义：`ok` 成功标志；`added` 本次新存图片；`skipped_duplicates` 已存在而自动跳过的重复图；`missing` 不存在的路径；`card_id` 卡片 ID。

## 目录与数据安全

```
错题本/
├── 错题桌面.html      # 离线看板（脚本自动重建，勿手工改）
├── data/cards.json    # 索引：图片 hash、标题、科目、笔记、标签、路径
└── images/            # 原图，按卡片 ID + 短 hash 命名
```

- 本仓库 `.gitignore` 已默认忽略 `data/`、`images/`、`错题桌面.html`：就算你在错题本目录里误执行 `git add .`，错题照片也不会被提交。
- 不要手工覆盖 `cards.json`；所有写入走脚本。
- 看板里的「已掌握」状态存在浏览器 `localStorage`，换浏览器不共享；重要进度可点「导出 Markdown」留档。

## 已知边界（坦诚说明）

- **不做内置 OCR**：脚本只负责存图、去重和展示，识别科目/标题靠模型看图；未写进 `--question` 或 `--note` 的文字，搜索框搜不到（想搜原文可让 AI 把题干摘要写进 `--question`）。
- **找图路径因客户端而异**：优先用消息附件路径；WorkBuddy 的剪贴板图落盘在 `~/.workbuddy/clipboard-images/`，SKILL.md 已内置按时间匹配与防旧图混入规则。在其他客户端首次使用建议先测试一张。
- **权限要求**：需要客户端允许 AI 执行本地 shell / Python 命令；纯网页对话（无本地工具权限）无法直接运行脚本。

## 项目结构

```
mistake-collector/
├── SKILL.md               # 技能入口（复制到各客户端 skills 目录的就是这一层）
├── scripts/
│   └── add_mistake.py     # 归档 CLI：原图落盘、SHA-256 去重、索引维护、重建 HTML 看板
├── README.md
├── LICENSE                # MIT
└── .gitignore
```

## License

MIT License — 随意使用、修改、二次分发。欢迎提 Issue 反馈各客户端的触发与找图兼容情况，或 PR 补充更多客户端的安装路径。
