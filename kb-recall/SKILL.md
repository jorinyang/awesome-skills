---
name: kb-recall
description: 本地知识库语义检索——覆盖月夜历来的客户、项目、交付场次与交付物（19000+ 内容块，含 PPT 页图的视觉转写）。**只要问题涉及某个具体客户 / 项目 / 场次 / 交付物的事实，就先查再答，不要凭印象**：既包括回忆式问法（"我以前是不是写过…"、"上次那个方案"），也包括听起来像普通问题的（"顺丰那场课的开场怎么设计的"、"中智药业的报价是多少"、"AO Lab 那套系统的链路"）。工具由 kb-local MCP server 提供（kb_map / kb_browse / kb_search / kb_get_doc / kb_neighbors / kb_find_visual / kb_resolve_link / kb_stats）。有哪些客户/场次用 kb_map 看实时清单，不要凭记忆。
version: 1.1.0
# ⚠️ 下面这个 triggers 字段 **DSH 不读**（技能目录只渲染 name + description，
#    见 dsh 的 packages/skill/tool-skill/src/index.ts renderCatalogEntries）。
#    改它不会影响技能被选中的概率；真正起作用的是上面的 description。
#    保留它只是为了别的 harness / 人工检索时能看懂适用场景。
triggers:
  - 我以前
  - 之前记过
  - 上次说
  - 我库里
  - 知识库里
  - 有没有记过
  - 那份课件
  - 那个方案
  - 某个客户
  - 回忆
  - 找一下我写的
  - recall
  - 历史交付
  # 下面这些是"话题式"触发（2026-09-23 补）——原先只覆盖回忆句式，
  # 而真正漏掉的是这类：听起来像普通问题，但答案只在库里。
  - 那场
  - 那节课
  - 场次
  - 交付物
  - 大纲
  - 配置单
  - 橙皮书
  - 报价
---

# kb-recall · 本地知识库检索

## 这个技能解决什么

月夜的知识库在 `C:\Users\Aorus\Desktop\Knowledge`，包含 **885 个 markdown、
1983 页 PPT 课件（含视觉转写）、1204 张图片、35 个 docx、12 个 pdf** 等。

**关键：涉及"过去做过什么"的问题，不要凭印象回答。** 先检索。
索引包含 PPT 页图的视觉转写，所以"那张讲 XX 的课件页说了什么"也是可以查的。

## 调用顺序（重要）

```
不确定库里有什么  →  kb_map()           拿全景地图（客户 / 场次 / 规模）
知道大致位置      →  kb_browse(path)    下钻目录，看具体文件
有具体问题        →  kb_search(query)   语义 + 关键词混合检索 ← 主力
命中片段要看全文  →  kb_get_doc(path)   取完整文档
片段被截断        →  kb_neighbors(id)   取前后相邻块
要找图/版式       →  kb_find_visual()   （多数情况 kb_search 就够）
结果里有云端链接  →  kb_resolve_link()  看链接本地记录 + 该用哪个技能抓
```

## kb_search 用法

```
kb_search(query, k=5, project="", client="", session="", doc_type="")
```

- `query` 可以是**模糊回忆**，不用是精确关键词。例如：
  - 「我上次提过的那个关于客服 Agent 的想法」
  - 「顺丰那场内训的开场是怎么设计的」
  - 「关于 FDE 的能力模型我写过什么」

- `k` 默认 **5**。**不够再加大到 8~12 重查一次，不要一上来就开很大。**
  实测：k=8 比 k=5 多 39% 上下文（≈841 token），而 eval 里正确结果全在前 3。
  按需付费，而不是每次都付。

### 三个过滤维度含义不同，别混用

| 参数 | 含义 | 取值示例 |
|---|---|---|
| `project` | **项目 / 业务线**（`Work/` 下的第一级目录） | `千问办公`、`中艺AI大赛`、`AO Lab`、`云南开大` |
| `client` | **客户名**（从交付场次名解析） | `顺丰集团`、`中智药业`、`厦门象屿`、`常熟农商行` |
| `session` | **交付场次**（`<客户>-<MMDD>`） | `顺丰集团-0913`、`中智药业-0826` |
| `doc_type` | 文档类型 | `md`、`html`、`pdf`、`docx`、`xlsx`、`pptx_text`、`caption` |

> ⚠️ 这是踩过坑的地方：像 `Work/千问办公/Output/场次/顺丰集团-0913/` 这样的路径，
> 它的 `project` 是**千问办公**，`client` 才是**顺丰集团**。
> 想找某个客户的交付物，用 `client="顺丰集团"` 或 `session="顺丰集团-0913"`，
> **不要**用 `project="顺丰集团"`（那会返回空）。
>
> 不确定有哪些取值时，先调 `kb_map()` 看三类清单。

**善用过滤**：已知客户或场次时务必带上，精度提升明显。


## 结果怎么读

每条结果自带定位信息，**不要忽略它们**：

| 字段 | 含义 |
|---|---|
| `file_path` | 文件在知识库中的相对路径，可直接喂给 kb_get_doc |
| `heading_path` | 标题层级链，如 `背景 > 问题定义`——判断上下文归属 |
| `page_no` | PPT 页码 |
| `[PPT页图]` 标记 | 该片段**由视觉模型转写**自课件页图，非原始文本 |
| `origin_file` | 转写内容对应的原始 pptx |
| `context_before/after` | 相邻块的预览，避免断章取义 |
| `open_hint` | 建议的下一步调用 |

**看到 `[PPT页图]` 要留一个心眼**：内容是视觉模型转写的，
数字、专有名词可能有误。涉及关键事实时，可提示用户复核原页图。

## 何时不该用

- 问的是**通用知识**（"RAG 是什么"）→ 直接回答，不用查库。
- 问的是**当天发生的事** → 库里没有，用别的工具。
- 只需**目录结构**（有哪些客户）→ `kb_map` 比 `kb_search` 更合适。

## 索引维护（不属于本技能）

索引构建/更新走 CLI，**不是 MCP 工具**：

```powershell
D:\AI\rag\.venv\Scripts\python.exe -m src.cli index --update   # 增量
D:\AI\rag\.venv\Scripts\python.exe -m src.cli index --full     # 全量
```

若怀疑索引陈旧，用 `kb_stats()` 看 `indexed_at`。
