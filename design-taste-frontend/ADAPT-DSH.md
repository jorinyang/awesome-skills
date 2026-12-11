# ADAPT-DSH — taste-skill 在 DSH 上的安装与改动记录

| 项 | 值 |
| --- | --- |
| 上游 | `https://github.com/Leonxlnx/taste-skill`（MIT，仍在活跃更新） |
| 版本 | tasteskill 2.5.1 |
| commit | `f6b76575f949707b4e3c37cd86cb44b0b98643e8` |
| 安装日期 | 2026-11-20 |
| 安装名 | `design-taste-frontend`（上游 frontmatter 里的 `name`，就是安装名） |
| 位置 | `C:\Users\Aorus\.dsh\skills\design-taste-frontend` —— **真目录**，不是 junction |
| 生效范围 | DSH 用户技能根，所有会话、所有工作目录可用；目录被监视，改 SKILL.md 热加载 |
| 体量 | 上游内容 1631 个文件、34.91 MB（`skills/taste-skill` 全量：assets/references/library/scripts）；装完含 4 个适配文件共 1635 个文件、35.09 MB |
| 依赖 | Node 22+（本机 v24.20.0）· Chrome 或 Edge（本机 Chrome 119 系，`C:\Program Files\Google\Chrome\Application\chrome.exe`）· ffmpeg **未装**（WebP 输出与首图手机裁切不可用，其余不受影响） |
| 上游快照 | `_upstream/MANIFEST.json`：1631 个文件逐一 sha256 + commit，用来核对「改没改、改了哪几个」 |

## 与上游的差异（只有这些）

### 1. `SKILL.md` frontmatter 的 `description`（重写）

原因：DSH 的技能目录只把描述的前 **500 字符**喂给模型（`catalogDescriptionMaxLength` 默认 500）。
上游描述约 1100 字符，真正的中英触发句（"Use this whenever you build, design, redesign..."）落在
500 字符之后，**等于没告诉模型什么时候用它**，而前面 500 字符只是"反模板化前端技能"的能力介绍。

改法：压成 490 字符（整段都在预算内），开头先放中文触发词与英文触发句，再补交付标准；
`name`、`hooks` 一律原样保留（`hooks` 是 Claude Code 的收尾门禁，DSH 不执行，但留着不碍事且便于比对上游）。

### 2. `SKILL.md` 末尾新增 `## Running in DSH`（约定）

写清 DSH 与 Claude Code 真正会出错的地方，不复制正文内容：

1. `<skill>` 一律替换成绝对路径；
2. **浏览器检查跑不进会话进程树**——改走 `scripts/dsh-run.mjs`（见 §3），并列出哪些脚本必须走、哪些直接跑；
3. 产物落盘规则（工作区或库外 Temp；不写技能目录；Chrome profile 不落知识库）；
4. 与 `ui-ux-pro-max` / `claude-design` / `redesign-skill` / `anatomy` / `wise-motion` 的分工；
5. `hooks.Stop` 在 DSH 不生效，收尾门禁要手动跑；
6. 指回本文件。

### 3. 新增两个脚本：浏览器检查的「会话外逃逸」

| 文件 | 作用 |
| --- | --- |
| `scripts/dsh-run-outside.ps1` | 把一条命令交给一次性计划任务跑（不在 DSH 进程树里），输出原样打印、退出码透传、跑完自删任务。移植自 `anatomy` 的同名脚本，task 名改成 `DSH-Taste-OneShot` |
| `scripts/dsh-run.mjs` | 上层包装：`node scripts/dsh-run.mjs <script> [args...]`，解析脚本路径（技能根 → scripts/），把每个参数加引号后交给上面那个 ps1 |

为什么必须加：**会话里起 headless Chrome 会立刻退出、返回码 0、零输出**（2026-11-20 用裸 Chrome 探针复测，
与 `anatomy` 2026-11-01 的记录一致）。本技能的验收链（consistency / gate / shoot / perf / layout check）
全在 headless Chrome 里跑，不逃逸就整条链用不了。

改法边界：两个脚本只做"进程调度"，不碰页面、不改检查逻辑；检查规则仍以上游脚本为准。

## 验证记录（2026-11-20）

| 项 | 结果 |
| --- | --- |
| DSH 技能目录注册 | `design-taste-frontend` 出现在 available_skills，描述为改写后的整段（未被截断）；改完 SKILL.md 后目录热更新，无需重启 |
| `skill` 工具加载 | 返回 28.8k→（改写后）正常正文，provider=filesystem，resourceBase 指向本目录 |
| 纯 Node 脚本 | `scripts/*.mjs` 全量 `node --check` 通过；`start.mjs deal --page software` 正常出三套色板与字体配对 |
| copy-lint | 在未构建的 `starter.html` 上跑通（0 FAIL 0 WARN），并经 `dsh-run.mjs` 跑通一次 |
| 浏览器检查（会话内） | 失败：`Chrome exited early (0)` —— 已知限制 |
| 浏览器检查（会话外） | 通过：裸 Chrome 探针拿到 DevTools ws；`consistency.mjs` 在 starter 模板上渲染 1440×900 与 390 两档，产出 50 张裁图 + `report.json`（34 FAIL / 12 WARN，全是占位符与 404 资源，符合"未构建模板"的预期），Chrome profile 与计划任务均自动回收 |
| 单次耗时 | 未构建模板、两档宽度约 8–10 分钟（模板里 404 的图片拖慢）；真实构建的页面会快些。一次浏览器任务控制在 15 分钟内 |

## 已知限制（如实记）

1. **会话内浏览器不可用**，所有页面验收必须走 `dsh-run.mjs`；它靠计划任务，需要用户会话处于登录状态（`Interactive only`）。
   补充（2026-11-20 复测）：会话内直接起 Chrome 不只失败，还会**留下一个 detached 的浏览器进程**（启动器退出码 0，浏览器本体没死、profile 留在 %TEMP%），要手动 `taskkill /PID <pid> /T /F` 清掉。所以不要在会话里直接跑 Chrome 做诊断，直接用 `dsh-run.mjs`。
2. **一次只能跑一个逃逸任务**：两个技能共用计划任务名会互相顶掉（本技能的 task 名已改成 `DSH-Taste-OneShot`，与 `anatomy` 的 `DSH-Anatomy-OneShot` 区分）。
3. **ffmpeg 缺失**：`photos.mjs` 的 WebP 输出与首图手机裁切不可用；其余功能不受影响。
4. **Claude Code 专有件不生效**：`hooks.Stop` 自动门禁、`npx skills` / plugin 安装路径、`$CLAUDE_*` 环境变量。
   `references/gate.md` 里讲 gate 如何找自己的那几段（按 `$CLAUDE_PLUGIN_ROOT` 等找）在 DSH 不适用——直接用绝对路径调用即可。
5. **上游 2.5.1 只保留一个技能** `design-taste-frontend`；旧的 `high-end-visual-design` 等已迁到
   `Leonxlnx/taste-skill-classics`，本机已有的 `redesign-skill` 是本地改造版，两者不冲突。

## 怎么更新（三步，别直接覆盖）

```powershell
# 1. 取新版到库外临时目录
$tmp = Join-Path $env:TEMP 'taste-skill-upd'
if (Test-Path $tmp) { Remove-Item $tmp -Recurse -Force }
git clone --depth 1 https://github.com/Leonxlnx/taste-skill.git $tmp
git -C $tmp rev-parse HEAD

# 2. 对比：现装目录 vs 新版（只看差异清单，不改任何东西）
#    现装文件的 sha256 全在 _upstream/MANIFEST.json 里；新版的差异用 robocopy /L 列
robocopy (Join-Path $tmp 'skills\taste-skill') 'C:\Users\Aorus\.dsh\skills\design-taste-frontend' /E /L /NJH /NJS /NFL /NDL

# 3. 重放三处改动：
#    a) 用新版内容覆盖 assets/ references/ library/ scripts/（但保留 dsh-run.mjs 与 dsh-run-outside.ps1）
#    b) 把新版 SKILL.md 的 frontmatter description 换成本文件 §1 的 497 字符版本
#    c) 在 SKILL.md 末尾重新追加 `## Running in DSH` 一节（本文件 §2 的六条）
#    最后重建 _upstream/MANIFEST.json（新 commit + 全部 sha256）
```

改动前先跑 `node --check` 全量脚本，并至少用 `consistency.mjs` 在 starter 模板上验证一次逃逸链没坏。

## 卸载

```powershell
Remove-Item 'C:\Users\Aorus\.dsh\skills\design-taste-frontend' -Recurse -Force
```

真目录，删了不会穿到别处。若目录被改成 junction，先删链接本身、不要 `-Recurse`。
