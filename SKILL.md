---
name: book-manager
description: 基于钉钉 AI 表格的图书管理系统技能。支持通过自然语言（语音转文字或文字输入）录入图书、处理借阅/归还、查询图书信息、生成统计报表。自动处理字段映射、借阅编号生成、库存联动更新等业务逻辑。依赖 dingtalk-ai-table skill 提供的 mcporter 通道。
version: 1.0.0
metadata:
  openclaw:
    requires:
      env:
        - DINGTALK_MCP_URL
      bins:
        - mcporter
        - python3
    primaryEnv: DINGTALK_MCP_URL
---

# 图书管理系统

基于钉钉 AI 表格的图书管理，支持自然语言录入、借还书、查询和统计。

## 系统配置

### Base 信息

- **Base 名称**: 图书管理系统
- **baseId**: `R1zknDm0WR6XzZ4Lt2RoxOnZWBQEx5rG`
- **访问地址**: https://docs.dingtalk.com/i/nodes/R1zknDm0WR6XzZ4Lt2RoxOnZWBQEx5rG

### 表1: 图书信息

- **tableId**: `KFn7zgt`

| 字段名 | fieldId | 类型 | 说明 |
|--------|---------|------|------|
| 书名 | `T3xoOhJ` | primaryDoc | 主字段，必填 |
| 作者 | `aidgASc` | text | |
| ISBN | `tkjWXaj` | text | |
| 出版社 | `0fkjcLH` | text | |
| 出版日期 | `Qeh5kxM` | date | YYYY-MM-DD |
| 分类 | `nd7rnVP` | singleSelect | 见下方选项 |
| 价格 | `knzcIRL` | currency(CNY) | 数字 |
| 库存数量 | `PckpD6F` | number | 馆藏总量 |
| 借出数量 | `3NznE4t` | number | 当前借出量 |
| 馆藏位置 | `VXIywhL` | singleSelect | 见下方选项 |
| 状态 | `a9oPyb1` | singleSelect | 见下方选项 |
| 评分 | `r4AJPvg` | rating | 1-5 星 |
| 备注 | `u1EGPV3` | text | |

**分类选项**: 文学、科技、历史、哲学、经济、教育、艺术、计算机

**馆藏位置选项**: A区-文学、B区-科技、C区-历史哲学、D区-经济管理、E区-综合

**状态选项**: 在馆、借出中、采购中、下架

### 表2: 借阅记录

- **tableId**: `bhJ2Jd5`

| 字段名 | fieldId | 类型 | 说明 |
|--------|---------|------|------|
| 借阅编号 | `SOdezIc` | primaryDoc | 格式 BRW-YYYY-NNN |
| 书名 | `dZL1Mg9` | text | |
| 借阅人 | `LljsCBM` | text | |
| 联系电话 | `gM5NAKc` | telephone | |
| 借阅日期 | `wQYXcPk` | date | YYYY-MM-DD |
| 应还日期 | `qVtr1sw` | date | YYYY-MM-DD |
| 实际归还日期 | `BEROE5Y` | date | 归还时填写 |
| 借阅状态 | `sorcdzA` | singleSelect | 见下方选项 |
| 备注 | `547A4d8` | text | |
| 操作人 | `yhnKpre` | text | 创建此记录的登录用户姓名 |

**借阅状态选项**: 借阅中、已归还、逾期未还、已续借

### 表3: 用户管理

- **tableId**: `nhTfxb4`

| 字段名 | fieldId | 类型 | 说明 |
|--------|---------|------|------|
| 姓名 | `Fu2uyuA` | text | 主字段，唯一标识 |
| 角色 | `xehnxT7` | singleSelect | 见下方选项 |
| 部门 | `j1e4bAM` | text | 可选 |
| 联系电话 | `VAzZBN2` | telephone | 可选 |
| 状态 | `LzNXxd0` | singleSelect | 见下方选项 |

**角色选项**: 管理员、主管、普通用户

**状态选项**: 启用、禁用

### 业务常量

- 默认借阅期限: **30 天**
- 借阅编号前缀: **BRW-**
- 借阅编号格式: **BRW-{年份}-{3位序号}**，如 BRW-2026-009

---

## 用户身份识别（每次会话开始时执行）

系统支持多用户权限管理，在处理任何业务操作前，必须先识别当前用户身份。

### 识别流程

1. **获取用户姓名**：询问用户"请问你的姓名是？"（或从龙虾上下文自动获取）

2. **查询用户管理表**：

```bash
mcporter call dingtalk-ai-table query_records \
  --args '{"baseId":"R1zknDm0WR6XzZ4Lt2RoxOnZWBQEx5rG","tableId":"nhTfxb4","keyword":"<用户姓名>","limit":5}' \
  --output text
```

3. **验证结果**：
   - 找到匹配记录 → 检查「状态」字段
     - 状态="启用" → 记住用户姓名和角色，进入正常流程
     - 状态="禁用" → 提示"你的账号已被禁用，请联系管理员"
   - 未找到匹配 → 提示"你尚未注册为系统用户，请联系管理员添加"

4. **会话期间保持身份**：一旦识别成功，整个会话期间保持该用户身份，无需重复询问

### 当前用户上下文

识别成功后，记住以下信息供后续操作使用：
- `当前用户姓名`: 用于填充「操作人」字段、权限过滤
- `当前用户角色`: 管理员 / 主管 / 普通用户

---

## 权限规则

不同角色拥有不同的操作权限：

| 能力 | 管理员 | 主管 | 普通用户 |
|------|--------|------|----------|
| 查看图书目录 | 全部 | 全部 | 全部 |
| 录入/编辑图书 | 可以 | 可以 | **不可以** |
| 查看借阅记录 | 全部 | 全部 | **仅自己的** |
| 借书/还书 | 所有人 | 所有人 | **仅自己** |
| 统计报表 | 全量 | 全量 | **仅自己的** |
| 管理用户 | 可以 | 不可以 | 不可以 |

### 权限检查时机

在执行以下操作前，检查当前用户角色：

1. **图书录入**：普通用户 → 拒绝，提示"录入图书需要管理员或主管权限"
2. **借书**：普通用户只能为自己借书（借阅人必须是自己的姓名）
3. **还书**：普通用户只能归还自己的借阅记录
4. **查询借阅记录**：普通用户查询时自动过滤，只返回自己的记录
5. **统计报表**：普通用户调用报表时，传入 `--user <姓名>` 参数
6. **用户管理操作**：仅管理员可执行

---

## 意图识别

收到用户输入后，先判断意图，再执行对应流程。

| 意图 | 触发关键词 | 执行流程 |
|------|-----------|---------|
| 图书录入 | 录入、添加、新书、入库、登记 | [图书录入流程](#图书录入流程) |
| 借书 | 借、借阅、借书、借了 | [借书流程](#借书流程) |
| 还书 | 还、归还、还书、还了 | [还书流程](#还书流程) |
| 续借 | 续借、续、延期 | [续借流程](#续借流程) |
| 查询 | 查、找、搜、有哪些、在哪、库存、能借吗 | [查询流程](#查询能力) |
| 统计 | 统计、报表、汇总、借阅率、多少本 | [统计报表](#统计报表) |
| 用户管理 | 添加用户、修改角色、禁用用户、查看用户 | [用户管理](#用户管理)（仅管理员） |

如果意图不明确，主动询问用户。

---

## 自然语言字段提取规则

用户可能通过语音转文字或直接打字输入，格式不固定。按以下规则从自然语言中提取字段：

### 图书字段提取

| 字段 | 识别模式 | 示例输入 | 提取结果 |
|------|---------|---------|---------|
| 书名 | `《XX》` 或 "书名" 后的内容 | "录入《三国演义》" / "新书三体" | 三国演义 / 三体 |
| 作者 | "作者XX"、"XX写的"、"XX著" | "作者罗贯中" | 罗贯中 |
| 出版社 | "XX出版社"、"XX出版" | "人民文学出版社" | 人民文学出版社 |
| 分类 | 匹配选项或同义词 | "分类文学" / "科幻小说" | 文学 / 科技 |
| 价格 | 数字 + 元/块/￥ | "45元" / "59.9块" | 45 / 59.9 |
| 库存 | 数字 + 本/册/套 | "3本" / "库存5册" | 3 / 5 |
| 馆藏位置 | "放在XX" / "XX区" | "放在A区" / "B区" | A区-文学 / B区-科技 |
| ISBN | ISBN 格式数字串 | "978-7-0200-0220-3" | 978-7-0200-0220-3 |
| 评分 | 数字 + 星/分 | "5星" / "评分4" | 5 / 4 |

### 分类同义词映射

| 标准分类 | 同义词（用户可能说的） |
|---------|---------------------|
| 文学 | 文学、小说、散文、诗歌、名著、文艺 |
| 科技 | 科技、科学、科普、科幻 |
| 历史 | 历史、史书、历史小说 |
| 哲学 | 哲学、思想、逻辑 |
| 经济 | 经济、金融、管理、商业、经管 |
| 教育 | 教育、教材、教辅、教学 |
| 艺术 | 艺术、美术、音乐、设计 |
| 计算机 | 计算机、IT、编程、软件、代码、算法、程序 |

### 分类→馆藏位置自动推断

如果用户未指定馆藏位置，按分类自动推断：

| 分类 | 自动分配位置 |
|------|------------|
| 文学 | A区-文学 |
| 科技、计算机 | B区-科技 |
| 历史、哲学 | C区-历史哲学 |
| 经济 | D区-经济管理 |
| 教育、艺术及其他 | E区-综合 |

### 借阅字段提取

| 字段 | 识别模式 | 示例 |
|------|---------|------|
| 借阅人 | 动词"借"前面的人名 | "张三借了三体" → 张三 |
| 书名 | 动词"借"后面的书名或 `《XX》` | "张三借了三体" → 三体 |
| 电话 | 11位连续数字 | "电话13800138000" → 13800138000 |

### 还书字段提取

| 字段 | 识别模式 | 示例 |
|------|---------|------|
| 借阅人 | 动词"还"前面的人名 | "张三还书了，三体" → 张三 |
| 书名 | 逗号/顿号后面的书名或 `《XX》` | "张三还书了，三体" → 三体 |

---

## 图书录入流程

> **权限要求**: 管理员 或 主管

### 步骤 0: 权限检查

如果当前用户角色是「普通用户」，拒绝执行并提示："录入图书需要管理员或主管权限，请联系管理员。"

### 步骤 1: 提取字段

从用户输入中按上述规则提取字段。**书名为必填**，其余字段有默认值：

| 字段 | 默认值 |
|------|-------|
| 作者 | （空） |
| 出版社 | （空） |
| 分类 | （空，录入时不传） |
| 价格 | 0 |
| 库存数量 | 1 |
| 借出数量 | 0 |
| 馆藏位置 | 按分类自动推断 |
| 状态 | 在馆 |

### 步骤 2: 检查重复

查询是否已存在同名图书：

```bash
mcporter call dingtalk-ai-table query_records \
  --args '{"baseId":"R1zknDm0WR6XzZ4Lt2RoxOnZWBQEx5rG","tableId":"KFn7zgt","keyword":"<书名>","limit":5}' \
  --output text
```

- 如果存在同名图书，询问用户："《XX》已存在，是否增加库存？"
- 用户确认增加库存 → 执行 update_records 更新库存数量
- 用户确认是不同的书 → 继续创建新记录

### 步骤 3: 创建记录

```bash
mcporter call dingtalk-ai-table create_records \
  --args '{"baseId":"R1zknDm0WR6XzZ4Lt2RoxOnZWBQEx5rG","tableId":"KFn7zgt","records":[{"cells":{"T3xoOhJ":"<书名>","aidgASc":"<作者>","tkjWXaj":"<ISBN>","0fkjcLH":"<出版社>","Qeh5kxM":"<出版日期>","nd7rnVP":"<分类>","knzcIRL":<价格>,"PckpD6F":<库存数量>,"3NznE4t":0,"VXIywhL":"<馆藏位置>","a9oPyb1":"在馆","r4AJPvg":<评分>}}]}' \
  --output text
```

省略用户未提供的字段（不要传空字符串，直接不传该 fieldId）。

### 步骤 4: 确认

向用户回显录入结果：书名、作者、分类、库存、位置、记录 ID。

---

## 借书流程

### 步骤 0: 权限检查

- 如果当前用户角色是「普通用户」，检查借阅人是否是自己：
  - 借阅人 == 当前用户姓名 → 允许
  - 借阅人 != 当前用户姓名 → 拒绝，提示："普通用户只能为自己借书"
- 管理员和主管可以为任何人借书

### 步骤 1: 提取字段

从输入中提取：借阅人（必填）、书名（必填）、联系电话（可选）。

### 步骤 2: 查询图书可用性

```bash
mcporter call dingtalk-ai-table query_records \
  --args '{"baseId":"R1zknDm0WR6XzZ4Lt2RoxOnZWBQEx5rG","tableId":"KFn7zgt","keyword":"<书名>","limit":5}' \
  --output text
```

从返回结果中找到匹配的图书，检查：
- 图书是否存在 → 不存在则提示"未找到该图书"
- `库存数量 - 借出数量 > 0` → 等于 0 则提示"该书已全部借出，暂无可借库存"
- 状态不是"下架" → 下架则提示"该书已下架"

记下该图书的 `recordId`、`库存数量`、`借出数量`。

### 步骤 3: 生成借阅编号

查询当前年度最大借阅编号：

```bash
mcporter call dingtalk-ai-table query_records \
  --args '{"baseId":"R1zknDm0WR6XzZ4Lt2RoxOnZWBQEx5rG","tableId":"bhJ2Jd5","keyword":"BRW-<当前年份>","sort":{"field":"SOdezIc","order":"desc"},"limit":1}' \
  --output text
```

- 有记录：取最大序号 + 1，补零到 3 位
- 无记录：从 001 开始
- 示例：当前最大为 BRW-2026-008 → 新编号 BRW-2026-009

### 步骤 4: 计算日期

- 借阅日期 = 今天（YYYY-MM-DD）
- 应还日期 = 今天 + 30 天（YYYY-MM-DD）

### 步骤 5: 创建借阅记录

```bash
mcporter call dingtalk-ai-table create_records \
  --args '{"baseId":"R1zknDm0WR6XzZ4Lt2RoxOnZWBQEx5rG","tableId":"bhJ2Jd5","records":[{"cells":{"SOdezIc":"<借阅编号>","dZL1Mg9":"<书名>","LljsCBM":"<借阅人>","gM5NAKc":"<电话>","wQYXcPk":"<借阅日期>","qVtr1sw":"<应还日期>","sorcdzA":"借阅中","yhnKpre":"<当前用户姓名>"}}]}' \
  --output text
```

电话未提供时不传 `gM5NAKc` 字段。`yhnKpre`（操作人）填充为当前登录用户的姓名。

### 步骤 6: 更新图书信息

```bash
mcporter call dingtalk-ai-table update_records \
  --args '{"baseId":"R1zknDm0WR6XzZ4Lt2RoxOnZWBQEx5rG","tableId":"KFn7zgt","records":[{"recordId":"<图书recordId>","cells":{"3NznE4t":<原借出数量+1>,"a9oPyb1":"<新状态>"}}]}' \
  --output text
```

状态更新规则：
- 新借出数量 == 库存数量 → 状态改为 "借出中"
- 新借出数量 < 库存数量 → 状态保持 "在馆"

### 步骤 7: 确认

向用户回显：借阅编号、书名、借阅人、借阅日期、应还日期。

---

## 还书流程

### 步骤 0: 权限检查

- 如果当前用户角色是「普通用户」，检查借阅人是否是自己：
  - 借阅人 == 当前用户姓名 → 允许
  - 借阅人 != 当前用户姓名 → 拒绝，提示："普通用户只能归还自己的借阅记录"
- 管理员和主管可以处理任何人的还书

### 步骤 1: 提取字段

从输入中提取：借阅人（必填）、书名（必填）。

### 步骤 2: 查找活跃借阅记录

```bash
mcporter call dingtalk-ai-table query_records \
  --args '{"baseId":"R1zknDm0WR6XzZ4Lt2RoxOnZWBQEx5rG","tableId":"bhJ2Jd5","keyword":"<书名>","limit":20}' \
  --output text
```

从返回结果中筛选：
- 书名匹配
- 借阅人匹配
- 借阅状态为 "借阅中" 或 "已续借"

如果找不到，提示："未找到 XX 借阅《XX》的记录，请确认书名和借阅人是否正确。"

记下该借阅记录的 `recordId` 和 `应还日期`。

### 步骤 3: 查询图书当前信息

用步骤 2 中的书名查询图书信息表，获取图书的 `recordId` 和当前 `借出数量`。

### 步骤 4: 更新借阅记录

```bash
mcporter call dingtalk-ai-table update_records \
  --args '{"baseId":"R1zknDm0WR6XzZ4Lt2RoxOnZWBQEx5rG","tableId":"bhJ2Jd5","records":[{"recordId":"<借阅recordId>","cells":{"BEROE5Y":"<今天日期>","sorcdzA":"已归还"}}]}' \
  --output text
```

### 步骤 5: 更新图书信息

```bash
mcporter call dingtalk-ai-table update_records \
  --args '{"baseId":"R1zknDm0WR6XzZ4Lt2RoxOnZWBQEx5rG","tableId":"KFn7zgt","records":[{"recordId":"<图书recordId>","cells":{"3NznE4t":<原借出数量-1>,"a9oPyb1":"在馆"}}]}' \
  --output text
```

### 步骤 6: 逾期检测

比较应还日期和今天日期：
- 今天 > 应还日期 → 提示 "该书逾期 X 天归还"
- 今天 <= 应还日期 → 提示 "按时归还"

### 步骤 7: 确认

向用户回显：书名、借阅人、归还日期、是否逾期。

---

## 续借流程

### 步骤 1: 查找活跃借阅记录

同还书流程步骤 2。

### 步骤 2: 更新应还日期

新应还日期 = 原应还日期 + 30 天：

```bash
mcporter call dingtalk-ai-table update_records \
  --args '{"baseId":"R1zknDm0WR6XzZ4Lt2RoxOnZWBQEx5rG","tableId":"bhJ2Jd5","records":[{"recordId":"<借阅recordId>","cells":{"qVtr1sw":"<新应还日期>","sorcdzA":"已续借","547A4d8":"续借一次"}}]}' \
  --output text
```

### 步骤 3: 确认

向用户回显：借阅编号、书名、新应还日期。

---

## 查询能力

根据用户查询意图，选择对应方式：

### 按分类查询

用户说："有哪些计算机类的书？"

```bash
mcporter call dingtalk-ai-table query_records \
  --args '{"baseId":"R1zknDm0WR6XzZ4Lt2RoxOnZWBQEx5rG","tableId":"KFn7zgt","keyword":"<分类名>","limit":50}' \
  --output text
```

从结果中筛选分类字段匹配的记录，展示书名、作者、可借数量（库存-借出）、位置。

### 按作者查询

用户说："刘慈欣写了哪些书？"

```bash
mcporter call dingtalk-ai-table query_records \
  --args '{"baseId":"R1zknDm0WR6XzZ4Lt2RoxOnZWBQEx5rG","tableId":"KFn7zgt","keyword":"<作者名>","limit":50}' \
  --output text
```

### 按书名查询 / 可用性查询

用户说："三体还有库存吗？" / "查一下三体"

```bash
mcporter call dingtalk-ai-table query_records \
  --args '{"baseId":"R1zknDm0WR6XzZ4Lt2RoxOnZWBQEx5rG","tableId":"KFn7zgt","keyword":"<书名>","limit":5}' \
  --output text
```

展示：书名、作者、库存数量、借出数量、**可借数量**（库存-借出）、状态、位置。

### 借阅人查询

用户说："张三借了哪些书？" / "我借了哪些书？" / "查看借阅记录"

**权限处理**：
- **普通用户**：无论用户说"查看所有借阅记录"还是查询他人，都只返回自己的记录。用 `keyword` 参数传入当前用户姓名。
- **主管/管理员**：可以查看所有人的记录，支持指定借阅人查询。

```bash
mcporter call dingtalk-ai-table query_records \
  --args '{"baseId":"R1zknDm0WR6XzZ4Lt2RoxOnZWBQEx5rG","tableId":"bhJ2Jd5","keyword":"<借阅人>","limit":50}' \
  --output text
```

从结果中筛选借阅人匹配的记录，展示借阅编号、书名、借阅日期、应还日期、状态。

> 普通用户查询时，`<借阅人>` 自动替换为当前用户姓名。

### 逾期查询

用户说："有哪些逾期未还的？"

```bash
mcporter call dingtalk-ai-table query_records \
  --args '{"baseId":"R1zknDm0WR6XzZ4Lt2RoxOnZWBQEx5rG","tableId":"bhJ2Jd5","keyword":"逾期未还","limit":50}' \
  --output text
```

同时也检查借阅状态为"借阅中"但应还日期已过的记录。

### 查询结果格式

以易读的表格形式展示，例如：

```
找到 3 本计算机类图书：

| 书名 | 作者 | 可借/库存 | 位置 | 状态 |
|------|------|----------|------|------|
| 深入理解计算机系统 | Randal E. Bryant | 1/3 | B区-科技 | 在馆 |
| Python编程从入门到实践 | Eric Matthes | 2/6 | B区-科技 | 借出中 |
```

---

## 统计报表

### 权限说明

- **管理员/主管**：查看全量统计数据
- **普通用户**：只能查看自己的借阅统计，调用脚本时添加 `--user <姓名>` 参数

### 简单统计（AI 代理直接完成）

对于简单统计，AI 代理查询数据后自行计算：

1. **全库总量**: query_records 图书信息表全量，计算总册数、总借出、在馆率（所有角色可见）
2. **逾期列表**: query_records 借阅记录表，筛选逾期记录（普通用户只看自己的）
3. **某人借阅汇总**: query_records 按借阅人筛选（普通用户只能查自己）

### 复杂统计（调用脚本）

对于需要聚合计算的复杂报表，使用辅助脚本：

```bash
# 库存总览报表（所有角色可见）
python3 scripts/generate_report.py inventory

# 借阅统计报表
# 管理员/主管：
python3 scripts/generate_report.py borrowing
# 普通用户：
python3 scripts/generate_report.py borrowing --user <当前用户姓名>

# 逾期报表
# 管理员/主管：
python3 scripts/generate_report.py overdue
# 普通用户：
python3 scripts/generate_report.py overdue --user <当前用户姓名>

# 分类分布统计（所有角色可见）
python3 scripts/generate_report.py category
```

脚本路径相对于本 skill 目录：`scripts/generate_report.py`。

脚本需要 `mcporter` 在 PATH 中。如果 mcporter 不在默认 PATH，使用完整路径调用。

---

## 用户管理

> **权限要求**: 仅管理员

### 添加用户

用户说："添加用户李四，角色主管，部门技术部"

**步骤**：
1. 从输入中提取：姓名（必填）、角色（默认"普通用户"）、部门（可选）、电话（可选）
2. 查询是否已存在同名用户
3. 创建用户记录：

```bash
mcporter call dingtalk-ai-table create_records \
  --args '{"baseId":"R1zknDm0WR6XzZ4Lt2RoxOnZWBQEx5rG","tableId":"nhTfxb4","records":[{"cells":{"Fu2uyuA":"<姓名>","xehnxT7":"<角色>","j1e4bAM":"<部门>","VAzZBN2":"<电话>","LzNXxd0":"启用"}}]}' \
  --output text
```

### 修改用户角色

用户说："把李四的角色改为普通用户"

**步骤**：
1. 查询用户记录获取 recordId
2. 更新角色字段：

```bash
mcporter call dingtalk-ai-table update_records \
  --args '{"baseId":"R1zknDm0WR6XzZ4Lt2RoxOnZWBQEx5rG","tableId":"nhTfxb4","records":[{"recordId":"<用户recordId>","cells":{"xehnxT7":"<新角色>"}}]}' \
  --output text
```

### 禁用用户

用户说："禁用李四的账号"

```bash
mcporter call dingtalk-ai-table update_records \
  --args '{"baseId":"R1zknDm0WR6XzZ4Lt2RoxOnZWBQEx5rG","tableId":"nhTfxb4","records":[{"recordId":"<用户recordId>","cells":{"LzNXxd0":"禁用"}}]}' \
  --output text
```

### 查看用户列表

用户说："查看所有用户" / "用户列表"

```bash
mcporter call dingtalk-ai-table query_records \
  --args '{"baseId":"R1zknDm0WR6XzZ4Lt2RoxOnZWBQEx5rG","tableId":"nhTfxb4","limit":50}' \
  --output text
```

以表格形式展示：姓名、角色、部门、状态。

---

## 错误处理

| 场景 | 处理方式 |
|------|---------|
| 图书不存在 | 提示 "未找到《XX》，是否需要先录入？" |
| 库存不足 | 提示 "《XX》已全部借出（库存X本，借出X本），暂无可借" |
| 重复借阅（同一人同一书） | 查询是否已有未还记录，有则提示 |
| 借阅记录找不到 | 提示确认书名和借阅人，列出相似记录 |
| mcporter 调用失败 | 重试一次；仍失败则提示检查 DINGTALK_MCP_URL 配置 |
| 用户输入信息不全 | 主动询问缺失的必填字段 |

---

## 对话示例

### 示例 1: 语音录入图书

> 用户: 录入一本新书 三国演义 作者罗贯中 人民文学出版社 分类文学 价格45元 库存3本 放在A区

AI 代理执行：
1. 意图 → 图书录入
2. 提取：书名=三国演义, 作者=罗贯中, 出版社=人民文学出版社, 分类=文学, 价格=45, 库存=3, 位置=A区-文学
3. 检查重复 → 无重复
4. create_records 创建图书
5. 回复："已录入《三国演义》，作者罗贯中，分类文学，库存3本，位置A区-文学。"

### 示例 2: 借书

> 用户: 张三借了三体 电话13800138000

AI 代理执行：
1. 意图 → 借书
2. 提取：借阅人=张三, 书名=三体, 电话=13800138000
3. 查询图书 → 三体存在，库存8，借出5，可借3本
4. 生成编号 BRW-2026-009
5. 创建借阅记录 + 更新图书借出数量为6
6. 回复："借阅成功！编号 BRW-2026-009，《三体》→ 张三，应还日期 2026-04-17。"

### 示例 3: 还书

> 用户: 张三还书了 三体

AI 代理执行：
1. 意图 → 还书
2. 提取：借阅人=张三, 书名=三体
3. 查找活跃记录 → BRW-2026-009，应还日期 2026-04-17
4. 更新借阅记录为已归还 + 更新图书借出数量
5. 逾期检测 → 未逾期
6. 回复："还书成功！《三体》已归还，按时归还。"

### 示例 4: 查询

> 用户: 有哪些计算机类的书

AI 代理执行：
1. 意图 → 查询，分类=计算机
2. query_records 查询
3. 格式化展示结果表格

### 示例 5: 统计

> 用户: 给我看看图书馆的整体情况

AI 代理执行：
1. 意图 → 统计
2. 运行 `python3 scripts/generate_report.py inventory`
3. 展示库存总览报表
