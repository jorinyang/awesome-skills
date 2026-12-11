# ADAPT-DSH · ui-ux-pro-max 在 DeepSeek Harness 的接入说明

本目录是 [ui-ux-pro-max-skill](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill)（MIT）在 DSH 的安装副本。上游设计目标是 Claude Code 插件；本机按 DSH 的技能加载器与交付通道做了**最小改造**，其余文件逐字节保持原样。

## 一、装在哪、为什么

| 项 | 值 |
|---|---|
| 安装目录 | `C:\Users\Aorus\.dsh\skills\ui-ux-pro-max` |
| 为什么在这 | `%USERPROFILE%\.dsh\skills` 是 DSH 的用户技能根（rank 500），**所有会话、所有工作目录都能用**，且目录被监视：改 `SKILL.md` 立即热加载，不用重启面板 |
| 目录形态 | **真目录**（不是 junction）。上游没有 Hermes 侧的对应副本，不存在双份真相问题 |
| 加载证据 | 装完后本会话的技能目录立刻多出 `ui-ux-pro-max` 条目，描述随 `SKILL.md` 改动即时更新 |
| 运行前置 | `python`（本机 Python 3.11.15）。脚本只用标准库，不联网、不装包 |

## 二、上游身份

| 项 | 值 |
|---|---|
| 仓库 | https://github.com/nextlevelbuilder/ui-ux-pro-max-skill |
| 版本 | `skill.json` → **2.15.0** |
| 提交 | `2de1134dc4d1cfe112934611ae5803ae17a1bd7e`（2026-11-19 02:04:54 +0100，`fix(projects): precompile sample styles so they render offline (#584)`） |
| 取用子目录 | `.claude/skills/ui-ux-pro-max`（上游给 Claude Code 的成品安装件，CI 有测试守它的脚本路径契约） |
| 许可证 | MIT，`LICENSE` 随目录保留 |
| 快照指纹 | `_upstream/MANIFEST.json`（81 个文件的路径 · sha256 · 字节数） |

## 三、改了什么（只有 1 个文件）

对照上游同路径：**79 个文件里 78 个字节一致**，唯一差异是 `SKILL.md`，做了三处改动。

| # | 改动 | 原状 | 现况 | 为什么 |
|---|---|---|---|---|
| 1 | `SKILL.md` frontmatter `description` | 纯英文，无中文触发词 | 前面加一段中文触发词（页面/看板/驾驶舱/原型/设计系统/配色/字体/无障碍/换皮…） | DSH 技能目录只把描述前 **500 字**喂给模型。纯英文描述在中文任务上匹配率低——`anatomy` 接入时踩过同一个坑 |
| 2 | 脚本路径 | `"${CLAUDE_PLUGIN_ROOT}/.claude/skills/ui-ux-pro-max/scripts/search.py"`（15 处） | `"C:/Users/Aorus/.dsh/skills/ui-ux-pro-max/scripts/search.py"` | `${CLAUDE_PLUGIN_ROOT}` 在 DSH 不存在；正斜杠路径在 pwsh / cmd / bash 三种 shell 下都能直接用 |
| 3 | 新增 `## Running in DSH` 一节 | 无 | 目录/解释器/调用示例/三条硬规矩/交付通道/与其它技能的分工 | 上游假定 Claude Code 的交付方式；DSH 要走 `present`、右侧预览、绝对路径图片，且**产物不许写进技能目录** |

**没有改**：全部 `data/`（80 风格、194 产品、194 配色、74 字体配对、130 UX 准则、图标/图表/动效/22 个技术栈的 CSV）、`scripts/`（含上游自带的 32 个测试）、`references/`（`quick-reference.md` · `pro-rules.md` 交付前清单）。

## 四、自查命令

```powershell
# 1) 目录与关键件在位
Test-Path "$env:USERPROFILE\.dsh\skills\ui-ux-pro-max\SKILL.md"
Test-Path "$env:USERPROFILE\.dsh\skills\ui-ux-pro-max\data\styles.csv"

# 2) 设计系统生成器出全段（PATTERN/STYLE/COLORS/TYPOGRAPHY/AVOID/PRE-DELIVERY CHECKLIST）
python "C:/Users/Aorus/.dsh/skills/ui-ux-pro-max/scripts/search.py" "fintech banking dashboard" --design-system -p Probe

# 3) 上游自带测试（可选，需要 pytest）
python -m pytest "C:/Users/Aorus/.dsh/skills/ui-ux-pro-max/scripts/tests" -q

# 4) 挂进全量回归的那条检查
node C:\Users\Aorus\Desktop\Knowledge\_meta\workbench\verify-ui-ux-spec.mjs
```

## 五、更新怎么做（不要用 `uipro update`）

上游的 npm CLI（`ui-ux-pro-max-cli`）会自动改写平台目录、可能把本文件的改造冲掉。更新走手工三步：

1. `git clone --depth 1 https://github.com/nextlevelbuilder/ui-ux-pro-max-skill.git <临时目录>`（库外 Temp）
2. 用 `.claude/skills/ui-ux-pro-max/` 覆盖本目录的 `data/ scripts/ references/ LICENSE`（**不要覆盖 `SKILL.md`**）
3. 手工把上游 `SKILL.md` 的三处改动重放到新版上（frontmatter description、15 处脚本路径、`## Running in DSH` 一节），然后重跑 `_upstream/MANIFEST.json` 生成与第四节的四条自查

**为什么不用 CLI**：`uipro` 是给 Claude/Cursor 等平台生成目录的；本机要的是「一个已改造的目录 + 可核对的指纹」，CLI 的目录结构和覆盖策略都可能带来未预期的写入。

## 六、已知限制（如实记）

1. **Python 必须在 PATH 上**。上游明说「AI 不许自己装 Python」——本机已满足，但如果哪天 `python` 解析到别的解释器，`search.py` 会失败；检查脚本会报出实际解释器。
2. **只覆盖视觉/交互判断层**。它不会替你写代码、不会装依赖、不改用户机器。
3. **设计系统输出是建议不是指令**。`SKILL.md` 原文就要求「先核对返回结果与产品/平台是否真的匹配，不合适就改写查询重试一次」；不许把未核对的输出直接 `--persist` 落盘。
4. **中文语料侧重英文产品分类**。194 个产品类型是英文关键词（`beauty spa`、`fintech banking`…）。中文需求要先翻成英文产品词再查，查不到就换词重试，不要硬套最接近的那条。
5. **修改 `SKILL.md` 后本文件要跟着改**。三处改动是补丁面，版本一升就得重放——这是本文件存在的理由。
