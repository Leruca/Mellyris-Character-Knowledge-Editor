# Development Handoff

This project is a Tkinter desktop editor for character, knowledge, map, and DND 3R reference data.

## Workspace

- Project path: `D:\跑团\我是作者 - 创作跑团模组\MM世界观\角色设定`
- Main entry: `knowledge_reader_gui.py`
- Application code: `app/`
- User data: `knowledge_base/`
- Rule/reference data: `knowledge_base/rules/`

## Data Placement Rule

All replaceable or user-extensible content must live under `knowledge_base/`.

This includes:

- knowledge entries
- characters
- maps
- rules/reference data
- future importable datasets
- future user-editable templates or content packs

The application code should only contain logic, UI behavior, schema handling, and minimal built-in defaults for first-run fallback. Do not add normal working content to `app/`, the project root, or other code/package folders if the user may later replace it independently.

If a new feature needs files that users can swap, edit, import, export, or carry between releases, put those files in a dedicated subfolder of `knowledge_base/`.

## Product Goals

Current goal: improve the DND rules support so the app can automatically generate a usable character sheet from the character data and rule references.

Long-term goal: evolve the project toward an automatically running DND tabletop simulation tool that can connect to an API-driven narrator or game master. The API should be able to describe scenes, adjudicate actions, reference the knowledge base, and use the generated character sheets/rules data as structured state.

When adding DND features, prefer structured data that can later be consumed by automation or an API. Avoid storing important rules only as display text if the value may be needed for calculation, validation, simulation, or prompt/context generation later.

Before building the turn-based combat system, add a square-grid map simulator. It must support mouse zoom/pan, visible square cells, terrain data, and enough token placement state for later combat movement/range rules.

Data structure bloat rule:

- Store user input and references; calculate derived values at runtime.
- Add structured fields only when the program will read them for calculation, validation, simulation, or API context.
- Keep descriptive prose in normal text fields instead of putting it into machine JSON.
- Avoid adding many speculative sub-objects before the matching system exists.
- Rule flat fields may remain for readability/backward compatibility, but automation should treat `rules` as the source of truth when present.

Long-term DND automation order:

1. Normalize rule and character data.
2. Complete automatic character sheet calculation.
3. Add the square-grid map simulator with terrain.
4. Add dice/check/action execution.
5. Add turn order and combat state.
6. Add rule-checked NPC/player automation.
7. Add API narration/GM behavior on top of local rules.

## DND Rule Schema Direction

Rule files keep their old flat fields for display and backward compatibility, but automation should prefer the optional `rules` object.

Current rule folders under `knowledge_base/rules/`:

- `races`
- `classes`
- `feats`
- `spells`
- `items`
- `skills`

Compatibility rule:

1. Read structured values from `rule["rules"]` first.
2. Fall back to old flat fields such as `hitDie`, `bab`, `skillPoints`, `abilityAdjustments`, `price`, and `weight`.
3. Keep flat fields human-readable; put machine-critical data into `rules`.

Current structured examples:

```json
{
  "class": {
    "hitDie": "d8",
    "bab": "medium",
    "saves": {"fort": "good", "ref": "poor", "will": "poor"},
    "skillPointsPerLevel": 2,
    "classSkills": [],
    "proficiencies": [],
    "featuresByLevel": {},
    "spellcasting": {}
  }
}
```

```json
{
  "race": {
    "abilityAdjustments": {"str": 0, "dex": 0, "con": 0, "int": 0, "wis": 0, "cha": 0},
    "size": "medium",
    "speedFt": 30,
    "languages": [],
    "traits": [],
    "vision": "",
    "favoredClass": ""
  }
}
```

```json
{
  "item": {
    "kind": "",
    "priceCopper": 0,
    "weightLb": 0,
    "slot": "",
    "weapon": {"damage": "", "critical": "", "range": "", "attackAbility": "", "enhancement": 0},
    "armor": {"armorBonus": 0, "shieldBonus": 0, "maxDex": "", "checkPenalty": 0},
    "effects": []
  }
}
```

The calculation layer is `app/dnd_rules.py` plus `app/dnd3r.py`. Keep parsing/compatibility helpers out of UI files.

Current DND sheet features:

- `app/dnd3r.py` builds a character-sheet-style summary, not only a reference checklist.
- Character DND data supports `race`, `classes`, `feats`, `spells`, `items`, `skills`, `wealth`, and `stats`.
- Skills are stored like item/class references: `rule.skill.listen 4` means 4 ranks.
- Equipment summaries read `rules.item.kind`.
  - `weapon` reads `rules.item.weapon.damage`, `critical`, `range`, `attackAbility`, and `enhancement`.
  - `armor` reads `rules.item.armor.armorBonus`, `shieldBonus`, `maxDex`, and `checkPenalty`.
- Combat summary currently calculates final saves, AC/touch AC/flat-footed AC, weapon attack bonuses, armor check penalties, and skill totals.
- Rule tabs have:
  - automatic structured-rule generation/merge when saving a single rule
  - structure warnings in overall validation
  - advanced tools for manual single generation, batch generation, and structure report
- Batch generation is all-or-nothing: if any rule cannot be parsed, no rules are written.

Migration goal:

- The structured-rule generation buttons are transitional migration/debug tools.
- Long term, rule editing should move toward automatic handling:
  - saving a single rule should automatically generate or merge structured `rules` when possible
  - validation should automatically report missing or unparseable structured fields
  - batch/manual generation buttons should eventually be hidden behind a debug mode or removed
- Current state: manual generation/report buttons are hidden under the rule tab's `高级工具` button. Keep them there until automatic handling is stable enough to remove them.

## Git Rules

- Do not commit `knowledge_base/`.
- Do not commit rule/reference data files unless the user explicitly asks for data changes to be committed.
- Program-only commits should usually stage `knowledge_reader_gui.py` and `app/`.
- Existing dirty `rules/` or `knowledge_base/rules/` files may be present in the worktree. Treat them as user/data changes and leave them alone.
- Before committing, verify staged files with:

```powershell
git diff --cached --name-only
```

## Required Checks

Run this before considering a program change done:

```powershell
py -m compileall -q knowledge_reader_gui.py app
```

For whitespace checks:

```powershell
git diff --check
```

`git diff --check` may print CRLF normalization warnings for existing data files. Those warnings are not necessarily task blockers, but syntax or whitespace errors are.

## Current Architecture

- `knowledge_reader_gui.py` wires the Tk app and mixins together.
- `app/ui_entries.py`: knowledge entry tab.
- `app/ui_characters.py`: character tab and DND panel.
- `app/ui_maps.py`: map tab.
- `app/ui_rules.py`: rules/reference tabs.
- `app/ui_knowledge_selector.py`: reference selection dialogs.
- `app/common_ui.py`: shared tree, drag/drop, money fields, common widgets.
- `app/app_actions.py`: open/save/validate actions.
- `app/storage.py`: data/rules loading and saving.
- `app/validators.py`: validation before save and full validation.
- `app/order_logic.py`: order helpers.
- `app/dirty_guard.py`: unsaved edit detection for tab and tree selection changes.

## Recent Behavior Requirements

- Switching tabs must detect unsaved edits.
- Switching selected items in the left tree must also detect unsaved edits.
- Confirmation behavior:
  - Yes: save current form, then leave.
  - No: discard current form edits, then leave.
  - Cancel: stay on the current page/item and preserve current form edits exactly.
- The confirmation dialog must not pop twice for one selection change.
- Restoring a tree selection after Cancel must not reload saved data over the current form.

## Dirty Guard Notes

`app/dirty_guard.py` compares a form snapshot with the saved in-memory item snapshot.

When changing form fields, add them to the matching snapshot methods:

- `entry_form_snapshot` / `entry_item_snapshot`
- `character_form_snapshot` / `character_item_snapshot`
- `map_form_snapshot` / `map_item_snapshot`
- `rule_form_snapshot` / `rule_item_snapshot`

If a new tab is added, update:

- `tab_form_snapshot`
- `tab_saved_snapshot`
- `save_tab_form`
- `reload_tab_form`
- any tab index mapping helpers if needed

## Encoding Notes

Several program files have had Chinese UI strings damaged by encoding issues in prior edits. Avoid writing Chinese text through shell commands that may use the wrong code page.

Safer options:

- Use `apply_patch` for small edits.
- Prefer ASCII UI text if the file already contains damaged strings and the exact Chinese text is not important.
- If Chinese text is required, make sure the file is written as UTF-8.

## Manual Smoke Tests

After unsaved-edit changes, manually verify:

- Edit a knowledge entry, click another entry, choose Cancel: text remains unchanged and selection stays on original entry.
- Repeat for character, map, and a rules item.
- Choose No: selection changes and form reloads the newly selected item.
- Choose Yes: item saves, selection changes, and no duplicate dialog appears.
- Switch tabs with unsaved edits and verify the same Yes/No/Cancel behavior.
