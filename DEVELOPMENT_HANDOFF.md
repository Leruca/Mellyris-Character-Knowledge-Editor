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
