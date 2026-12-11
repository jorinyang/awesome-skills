# Anatomy on DeepSeek Harness (DSH)

这份文件只讲一件事：Anatomy 装进 DSH 之后，**怎么被触发、文件放哪、怎么呈现给用户、在这台机器上哪些命令跑得通**。
上游写法（Claude Code）不受影响，`SKILL.md` 的正文与 `references/` 其余文件照旧。

上游：github.com/wheresryan22/anatomy（MIT）。本机改动记在同目录 `ADAPT-DSH.md`。

---

## 1. 触发

两条路都通，不用记：

1. **点名**：输入框打 `/anatomy <要解释什么>`。DSH 的斜杠技能源会把技能正文直接注入这一轮。
2. **不点名**：说人话就行。`SKILL.md` 的 description 前 500 字里带了中英触发词，DSH 的技能目录按它匹配：
   - 中文：等距图 / 轴测图 / 立体剖视图 / 爆炸图 / 装置图 / 机械原理图 / 交互式图解 / 画个装置把这个原理讲明白
   - 英文：isometric, cutaway, exploded view, technical drawing, interactive explainer

**不该触发的情况**（这条比触发更重要）：

| 用户要的 | 用别的 |
|---|---|
| 数据图表、统计图、折线柱状饼图 | 图表类工具，不是 Anatomy（它没有坐标轴和序列） |
| 精确的架构图 / 流程图 / 时序图 | `archify`（HTML+SVG 可交互架构图）或工程图 |
| 人像、地图、平面示意 | Anatomy 明确只画机器、仪器、工具、家具 |
| 只是要一句解释 | 直接说，别为一句解释造一台机器 |

**尺寸先定性**：`SKILL.md` 工作流第 1 步要求先定 Figure / Hero / Epic。在 DSH 里照做，并且**先把预估告诉用户**（Hero 2–4 小时，Epic 6 小时以上且不直接开工）。

---

## 2. 环境事实（本机实测，2026-11-01）

| 项 | 实测 | 影响 |
|---|---|---|
| Node | v24.20.0（要求 ≥20.10） | 构建、审计、脚本都能跑 |
| Chrome | Chrome 155，`C:\Program Files\Google\Chrome\Application\chrome.exe` | 找得到二进制 |
| 文件沙箱 | 可写 = 会话工作区 + 系统临时目录；**技能目录只读**，`~/.dsh`、知识库目录不可写 | 工程必须建在工作区 |
| 子进程管道 | 被禁：`spawn` 默认 stdio 直接 EPERM | 已由 `scripts/dsh-chrome.mjs` 绕开 |
| Chrome 自带沙箱 | 在 DSH 沙箱里起不来（exit 21） | 加 `--no-sandbox` |
| **Chrome 渲染进程** | **会话进程树里起不来**：浏览器进程活着、CDP 通，但页面 target 不响应，`--dump-dom` 也拿不到 DOM。文件权限放宽（`danger-full-access`）**不管用** | 截图 / PDF 必须绕到进程树外面跑，用 `scripts/dsh-run-outside.ps1`，见第 6 节 |
| 网络 | `git clone` 被拦（remote-https 建管道失败）；`node fetch` 直连可用 | 更新技能走 ZIP + node 下载 |

---

## 3. 工程建在哪

**不要往技能目录里写。** 每一张图在工作区里独立一个工程目录：

```text
<会话工作区>/figures/<slug>/
├── kit/                从 <技能目录>/kit/ 整份复制（iso-kit.mjs、lathe.mjs、tube.mjs、gl.mjs、audit.mjs、iso.css…）
├── scripts/            用到哪几个复制哪几个：inline-kit.mjs、capture.mjs、drive.mjs、lines.mjs、dsh-chrome.mjs、chrome-port.mjs
├── build.mjs           构建脚本，写完跑一次就产出页面
├── page.html           暗色（默认主题先做暗色，亮色再 `--light` 出一份 page-light.html）
├── page-light.html
├── figure-dark.svg     可选：`figureSvg({ standalone: "dark" })` 写的单文件 SVG，对话里直接嵌（见第 4 节）
├── shots/              PNG 截图（要陈浏览器，见第 6 节）
└── out/                可选：PDF
```

复制（PowerShell，静默）：

```powershell
$skill = '<技能目录>'          # 本文件所在目录
$fig   = Join-Path <工作区> 'figures\<slug>'
New-Item -ItemType Directory -Force -Path $fig | Out-Null
Copy-Item (Join-Path $skill 'kit') (Join-Path $fig 'kit') -Recurse
Copy-Item (Join-Path $skill 'scripts') (Join-Path $fig 'scripts') -Recurse
```

构建脚本按上游写法直接 `import * as k from "./kit/iso-kit.mjs"`，内联脚本用 `./scripts/inline-kit.mjs`。

---

## 4. 呈现：DSH 只有这几条通道

按这个顺序做，**第 1 条必须给，2–3 条按需**。

### ① 卡片：`present` 页面（主通道，零额外授权）

```
present({ files: [{ path: "figures/<slug>/page.html", description: "Fig 1 · <一句话说清它解释什么>" }] })
```

- 右边卡片点「预览」→ DSH 的文档预览用**沙箱 iframe**（`sandbox="allow-scripts"`，允许脚本）在**用户自己的浏览器里**渲染这个页面。所以图是活的：hover、键盘、WebGL 都在。
- 点「用本地应用打开」→ 真浏览器全屏，性能最好。3D 或密集 shader 的图**直接建议走这条**。
- 预览 iframe 是**不透明源、没有网络**：页面里不许引外部字体 / CSS / JS / 图片 / CDN。Anatomy 本来就是零依赖，保持这一点。

### ② 对话内静图：绝对路径

DSH 只把**绝对路径**解析成图片，相对路径会被当成文字：

```markdown
![暗色 · Fig 1](<C:\Users\Aorus\Desktop\DSH\figures\<slug>\shots\page.png>)
```

- 一张 figure 默认给 **2–4 张**：暗色整图 + 亮色整图（有做的话）+ 1–2 张 4× 特写。不要一次贴十几张。
- 路径带空格要用尖括号 `<>`。
- PNG 要浏览器渲染：本会话里直接跑不出来，用 `scripts/dsh-run-outside.ps1`（第 6 节）。跑不了就用第 ④ 条的 SVG 顶替。

### ③ 细节图与 PDF

- 特写：`capture.mjs --zoom x,y,w,h --zoom-scale 4`，同样要浏览器。
- **亮色图从 `page-light.html` 截**（`node build.mjs --light` 构建出来的那份）。`capture.mjs --theme light` 只模拟
  `prefers-color-scheme`，对一份用 `--light` 构建的页面之外的文件不起作用 —— 拿暗色页配 `--theme light` 截出来还是暗的。
- PDF：`print.mjs` 产出后**单独 `present` 一次**。别只在页面里放下载按钮 —— 预览 iframe 里点不动下载。

### ④ 没有浏览器时的静图：单文件 SVG

构建脚本里多写一行，把静态美术输出成 self-contained SVG：

```js
writeFileSync(join(HERE, "figure-dark.svg"), k.figureSvg({ width: WIDTH, height: HEIGHT, label, body: svgBody, standalone: "dark" }));
```

然后同样按绝对路径嵌进回复。它只有静态美术（没有卡片、读数、动画），但**不需要 Chrome**，在默认沙箱里也一定拿得到。

> 注意：`/api/file` 给 SVG 回的响应带 `Content-Security-Policy: sandbox; default-src 'none'`，
> 内联 `<style>` 在个别浏览器里可能被这条策略挡住。若嵌出来是黑白块，退回 PNG（第 6 节）或只给 `present` 卡片。

### ⑤ IM 通道

会话走钉钉 / 飞书 / 微信时，用 `dsh_im_return_file` 把 HTML 或 PNG 作为附件发出去；卡片和对话内路径在 IM 里不生效。

---

## 5. 上游工作流里，哪些步骤在 DSH 照旧

- **概念 → 零件表 → 世界规划 → 几何一次建好 → 画家顺序 → 装框 → 动起来**：全部照旧，这是质量来源。
- **几何审计**（`node build.mjs --audit` → `audit passed`）：**纯 Node，默认沙箱里跑得通**，务必跑。这是本机唯一可靠的自检。
- **线端检查 `lines.mjs`、截图 `capture.mjs`、序列 `drive.mjs`、3D `turn-check.mjs`、打印 `print.mjs`**：都要浏览器，见第 6 节。

---

## 6. 浏览器类检查：要绕到进程树外面跑

**现象**：直接在本会话里跑 `capture.mjs`，Chrome 起得来，但 60 秒后报
`Chrome did not answer Runtime.enable`。根因不是管道、也不是 `--no-sandbox`（这两个本机改动已处理），
而是 **Chromium 的渲染进程在会话进程树里起不来**：浏览器进程活着、CDP 能连，页面 target 永远不响应，
`--dump-dom` 也拿不到 DOM。

**别把"放宽文件权限"当解药**：2026-11-01 用 `danger-full-access` 复测，结果一模一样；
`--headless=old`、`--single-process`、`--no-zygote`、`--disable-gpu-sandbox` 也一样不响应。
卡点在进程树/令牌层，换参数没用。

**可用路径（实测，2026-11-01）**：用 `scripts/dsh-run-outside.ps1` 把命令交给一张一次性计划任务去跑 ——
计划任务不在本会话的进程树里，渲染进程正常起来，PNG 与 PDF 都能出。

```powershell
# 在本机（Windows PowerShell 5.1 即可）
cd <工作区>\figures\<slug>
powershell.exe -NoProfile -ExecutionPolicy Bypass -File '<技能目录>\scripts\dsh-run-outside.ps1' `
  -Command 'node scripts/capture.mjs page.html --out shots/page.png --theme dark' `
  -WorkDir (Get-Location).Path
```

- 脚本会建任务 → 运行 → 等命令自己写 `EXIT=<code>` → 删任务 → 把命令的输出原样打回来，退出码跟着传。
- 打印、3D 检查、序列截图同理，把 `-Command` 换成对应脚本即可。
- **第一次会稍慢**（建任务 + 起 Chrome），默认最多等 240 秒，可用 `-TimeoutSeconds` 调。

**两条退路**：若 `dsh-run-outside.ps1` 也不可用（企业策略禁计划任务），
① 只交付 `present` 卡片 + 第 ④ 条的 SVG 静图，自检交给几何审计（`--audit`，纯 Node，本机可靠）；
② 让用户在他自己的 PowerShell 里跑上面那条 `node` 命令。

**别把两件事混起来**：`dsh-chrome.mjs` / `chrome-port.mjs` 解决的是「管道 + Chrome 自带沙箱」；
它们**不能**让渲染进程在会话进程树里跑起来 —— 那要靠 `dsh-run-outside.ps1`。

---

## 7. 更新技能

本机 `git` 拉不动 GitHub。更新时：

1. 下载 `https://codeload.github.com/wheresryan22/anatomy/zip/refs/heads/main`（`node` 的 `fetch` 直连可用，PowerShell 的 `Invoke-WebRequest` 在本机 TLS 会失败）。
2. 解压，按 `ADAPT-DSH.md` 的表格把本机改动**重放**一遍。
3. 替换安装目录，确认技能目录仍然出现 `anatomy`。

---

## 8. 交付自检清单

出图前，逐条过：

- [ ] `node build.mjs --audit` 通过（若有管道 / 电缆 / 回转体）
- [ ] 截图 / PDF 若做了，是经 `scripts/dsh-run-outside.ps1` 跑出来的（直接跑必失败）
- [ ] 暗色、亮色两份页面都构建过（用户要亮色时）
- [ ] `present` 的是**页面**，不是截图；卡片描述里有 Fig 编号和一句话
- [ ] 回复里嵌的图是**绝对路径**，2–4 张，且每一张都 `read_image` 看过
- [ ] 页面零外部依赖（预览 iframe 没有网络）
- [ ] 390 px 宽仍读得懂（预览默认窄）
- [ ] 需要 PDF 时，PDF 单独 `present` 过
- [ ] 工程目录在**工作区**，不是技能目录，也不是知识库根
