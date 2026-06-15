# Mellyris-Character-Knowledge-Editor

GitHub: [Mellyris-Character-Knowledge-Editor](https://github.com/Leruca/Mellyris-Character-Knowledge-Editor)

这是一个本地 JSON 知识库 GUI 工具，用于角色扮演设定管理。

## 文件夹结构

默认使用多文件结构：

```text
knowledge_base/
  entries/
    knowledge.ciel_curse.json
    knowledge.nonhuman_expulsion_order.json
  characters/
    character.memora.json
    character.ciel.json
```

每个知识条目和角色都是独立 JSON 文件，方便拆分、版本管理和手动编辑。

旧版单文件 `knowledge_base.json` 仍可通过“导入旧 JSON”打开；程序会优先读取 `knowledge_base/` 文件夹。

## 功能

- 管理知识条目：新增、修改、删除
- 管理角色：新增、修改、删除
- 条目和角色都支持分类路径，例如 `乌鸦国/Varlos`
- 知识条目支持父条目 ID，例如 `knowledge.varlos_conflict`
- 知识条目层级会根据父条目自动推导；没有父条目时可手动填写 `1`、`2`、`3`
- 角色的 `level` 推荐用于表示重要程度，不表示父子层级；以下只是推荐约定，可按使用者理解自行调整：
  - `1` 核心角色：没有这个角色故事主线就彻底不成立，例如 Sashu、Ciel
  - `2` 重要角色：没有这个角色主线故事会不完整，例如 Memora、Memoir、Matruphoria
  - `3` 地区重要角色：在地区剧本中发挥重要作用
  - `4` 地区普通角色：地区剧本配角
  - `5` 其他配角
- 角色可配置：
  - 已知知识 ID
  - 不知道的知识 ID
  - 误解
  - 年龄
  - 性别
  - 种族
  - 外貌描述：身体补充
  - 外貌描述：服装
  - 性格描述
  - 个人经历
  - 说话风格
- 可生成角色扮演上下文
- 角色扮演输出页右侧包含 3R 任务卡栏位：职业、专长、魔法、物品
- 3R 栏位会保存到角色 JSON 的 `dnd3r` 字段，并自动生成规则核对任务卡
- 可校验缺失引用
- 分类路径输入框支持 `Tab` 自动补全
- 父条目 ID 输入框支持悬停预览、点击跳转和 `Tab` 补全
- 知识 ID 输入区支持 `Tab` 自动补全
- 鼠标悬停在知识 ID / 角色 ID 上可预览
- 双击或 `Ctrl + 左键` 点击知识 ID / 角色 ID 可快速跳转
- 角色支持“扩展 JSON”，可自由添加外貌、装备、目标、禁忌等任意字段
- 角色编辑区右侧有整体大滚动条
- 每个多行字段都有独立小滚动条，适合填写长文本
- 左侧树状图支持右键菜单：
  - 重命名条目/角色
  - 重命名分类
  - 添加子条目/子角色
  - 添加同级条目/同级角色
  - 添加子分类/同级分类
  - 删除条目/角色
- 左侧树状图支持拖拽：
  - 拖动条目/角色到分类上，会移动到该分类
  - 拖动知识条目到另一个知识条目上，会设置为其子条目
  - 角色不能作为目录，不允许把角色拖到角色下面
  - 拖动分类到分类或条目/角色上，会整体移动该分类路径
- 分类节点和具体条目/角色节点有不同前缀与颜色：
  - `▸` 表示分类
  - `◆ L` 表示知识条目
  - `◆ R` 表示角色
- 拖动时底部状态栏会显示正在拖动的对象和目标位置
- 拖动时树状图会高亮当前目标节点，松开鼠标后才会执行移动

## 快捷操作

- 分类路径：输入一半后按 `Tab` 补全，例如 `乌鸦` -> `乌鸦国`
- 父条目 ID：填写后会形成真正父子层级，例如 `knowledge.memoir_unit_destroyed` 的父条目可以是 `knowledge.memoir_varlos_actions`
- 引用 ID：输入一半后按 `Tab` 补全，例如 `knowledge.ciel` -> `knowledge.ciel_curse`
- 引用跳转：在 ID 上双击，或按住 `Ctrl` 左键点击
- 引用预览：鼠标移动到 ID 上停留即可显示简短预览
- 树状图操作：在左侧树上右键打开菜单；按住左键拖动节点可调整目录或父子关系
- 树状图多选移动：用 `Ctrl` / `Shift` 多选后拖动其中一个选中项，可把选中项共同移动到目标路径
- 撤销/重做：`Ctrl + Z` 撤销上一次移动或删除，`Ctrl + Y` 重做

## 自由角色字段

角色页的“扩展 JSON”用于突破固定格式限制。例如：

```json
{
  "goals": [
    "保持清净生活",
    "不让 Ciel 死"
  ],
  "forbiddenKnowledge": [
    "Memoir 部队已经覆灭"
  ]
}
```

## 运行

```powershell
python knowledge_reader_gui.py
```

首次运行会自动生成 `knowledge_base/` 文件夹。

## 打包 exe

安装 PyInstaller 后：

```powershell
python -m PyInstaller --onefile --windowed --name Mellyris-Character-Knowledge-Editor knowledge_reader_gui.py
```

生成的 exe 位于：

```text
dist/Mellyris-Character-Knowledge-Editor.exe
```

## External Rules Reference

The main tab bar includes separate reference tabs for races, classes, feats, spells, and items. These tabs are intended for D&D 3R-style external reference data and sit alongside the knowledge and character tabs.

Each rule type has a fixed JSON shape. Examples include item `price + description`, class `name + hitDie + description`, and spell `spellLevel + description`.

The character editor has a separate DND reference column for linking a character to race, class, feat, spell, and item rule IDs.

The rules reference library is stored inside the knowledge base folder:

```text
knowledge_base/
  rules/
  races/
  classes/
  feats/
  spells/
  items/
```

Old top-level `rules/` folders are still read as a compatibility fallback when `knowledge_base/rules/` has no rule files.

At this stage the tab layout and fixed-field editors are provided first. Large-scale rule table import can be added later.

## Structured DND Rules

Flat rule fields are still supported for old data and display, but new automation reads `rules` first.

Examples:

```json
{
  "id": "rule.class.fighter",
  "type": "classes",
  "name": "Fighter",
  "hitDie": "d10",
  "bab": "high",
  "skillPoints": "2",
  "rules": {
    "class": {
      "hitDie": "d10",
      "bab": "high",
      "saves": {"fort": "good", "ref": "poor", "will": "poor"},
      "skillPointsPerLevel": 2,
      "classSkills": [],
      "proficiencies": [],
      "featuresByLevel": {}
    }
  }
}
```

```json
{
  "id": "rule.item.long_sword",
  "type": "items",
  "name": "Long Sword",
  "price": 1500,
  "weight": 4,
  "rules": {
    "item": {
      "kind": "weapon",
      "priceCopper": 1500,
      "weightLb": 4,
      "weapon": {"damage": "1d8", "critical": "19-20/x2", "range": ""}
    }
  }
}
```

The current calculation uses structured race ability adjustments, class hit die/BAB/saves/skill points/class skills, and item price/weight. Missing structured data falls back to the old flat fields.
