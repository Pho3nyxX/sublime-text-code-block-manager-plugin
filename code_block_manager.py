import json
import os
import sublime
import sublime_plugin
import uuid


LANGUAGES = [
    {"name": "Java", "scope": "source.java"},
    {"name": "JavaScript", "scope": "source.js"},
    {"name": "TypeScript", "scope": "source.ts"},
    {"name": "Python", "scope": "source.python"},
    {"name": "C", "scope": "source.c"},
    {"name": "C++", "scope": "source.c++"},
    {"name": "HTML", "scope": "text.html.basic"},
    {"name": "CSS", "scope": "source.css"},
    {"name": "SQL", "scope": "source.sql"},
    {"name": "JSON", "scope": "source.json"},
    {"name": "C#", "scope": "source.cs"},
    {"name": "PHP", "scope": "embedding.php"},
    {"name": "Ruby", "scope": "source.ruby"},
    {"name": "Go", "scope": "source.go"},
    {"name": "Rust", "scope": "source.rust"},
    {"name": "Bash", "scope": "source.shell"},
    {"name": "YAML", "scope": "source.yaml"},
    {"name": "XML", "scope": "text.xml"},
    {"name": "Markdown", "scope": "text.html.markdown"}
]

BLOCKS_SETTING = "code_block_manager_blocks"
SIDECAR_VERSION = 2
REGION_PREFIX = "code_block_manager_"
SYNTAX_PREFIX = "GeneratedCodeBlocks_"


def get_sidecar_file(view):

    filename = view.file_name()

    if not filename:
        return None

    return filename + ".codeblocks.v2.json"


def get_legacy_sidecar_file(view):

    filename = view.file_name()

    if not filename:
        return None

    return filename + ".codeblocks.json"


def get_document_key(view):

    filename = view.file_name()

    if not filename:
        return None

    return os.path.abspath(filename)


def get_central_store_file():

    return os.path.join(
        os.path.dirname(os.path.abspath(__file__)),
        "code_blocks.json"
    )


def read_central_store():

    store_file = get_central_store_file()

    if not os.path.exists(store_file):
        return {}

    try:

        with open(store_file, "r", encoding="utf-8") as file:
            data = json.load(file)

        if not isinstance(data, dict):
            raise ValueError("Invalid code block storage format.")

        return data

    except (OSError, json.JSONDecodeError, ValueError) as error:

        sublime.status_message(
            f"Could not read code block storage: {error}"
        )

        return None


def write_central_store(data):

    store_file = get_central_store_file()

    try:

        with open(store_file, "w", encoding="utf-8") as file:
            json.dump(data, file, indent=4)

        return True

    except OSError as error:

        sublime.status_message(
            f"Could not save code block storage: {error}"
        )

        return False


def create_block_id():
    return str(uuid.uuid4())


def create_region_key(block_id):
    return REGION_PREFIX + block_id


def make_marker(block_id, is_start):
    prefix = "\u2063" if is_start else "\u2064"
    tag_characters = []

    for character in block_id.replace("-", "")[:8]:
        if character.isdigit():
            tag_characters.append(chr(0xE0030 + int(character)))
        else:
            tag_characters.append(
                chr(0xE0061 + ord(character) - ord("a"))
            )

    return prefix + "".join(tag_characters) + "\U000E007F"


def marker_regex(marker):
    return marker


def get_blocks(view):
    return view.settings().get(BLOCKS_SETTING, [])
    
def get_all_views():

    views = []

    for window in sublime.windows():
        for view in window.views():
            if view.is_valid():
                views.append(view)

    return views


def find_block_markers(view, block):
    start_marker = make_marker(block["id"], True)
    end_marker = make_marker(block["id"], False)

    start_region = view.find(start_marker, 0)
    end_region = view.find(end_marker, 0)

    if start_region is None or end_region is None:
        return None

    if start_region.begin() >= end_region.begin():
        return None

    return start_region, end_region


def refresh_block_regions(view):
    for block in get_blocks(view):
        markers = find_block_markers(view, block)

        if markers is None:
            view.erase_regions(block["region_key"])
            continue

        start_marker, end_marker = markers

        view.add_regions(
            block["region_key"],
            [
                sublime.Region(
                    start_marker.end(),
                    end_marker.begin()
                )
            ],
            "",
            "",
            sublime.HIDDEN | sublime.PERSISTENT
        )


def get_block_regions(view):
    result = []

    for block in get_blocks(view):
        markers = find_block_markers(view, block)

        if markers is None:
            continue

        start_marker, end_marker = markers

        result.append({
            "id": block["id"],
            "language": block["language"],
            "scope": block["scope"],
            "start": start_marker.begin(),
            "end": end_marker.end()
        })

    return result


def save_blocks(view):

    document_key = get_document_key(view)

    if not document_key:
        return False

    store = read_central_store()

    if store is None:
        return False

    store[document_key] = {
        "version": SIDECAR_VERSION,
        "blocks": [
            {
                "id": block["id"],
                "language": block["language"],
                "scope": block["scope"]
            }
            for block in get_blocks(view)
        ]
    }

    return write_central_store(store)


def generate_syntax(view=None):
    lines = [
        "%YAML 1.2",
        "---",
        "name: Generated Code Blocks",
        "scope: text.plain",
        "version: 2",
        "",
        "contexts:",
        "  main:"
    ]

    seen_blocks = set()
    patterns = []

    for current_view in get_all_views():
        for block in get_blocks(current_view):

            block_id = block["id"]

            if block_id in seen_blocks:
                continue

            seen_blocks.add(block_id)

            start_marker = make_marker(block_id, True)
            end_marker = make_marker(block_id, False)

            patterns.extend([
                "    - match: '" + marker_regex(start_marker) + "'",
                "      embed: scope:" + block["scope"],
                "      embed_scope: meta.embedded.code",
                "      escape: '" + marker_regex(end_marker) + "'"
            ])

    if patterns:
        lines.extend(patterns)
    else:
        lines.append("    - match: '(?!)'")

    return "\n".join(lines) + "\n"


def get_generated_syntax_path(view=None):
    filename = "GeneratedCodeBlocks.sublime-syntax"

    return os.path.join(
        sublime.packages_path(),
        "User",
        filename
    )


def write_generated_syntax(view=None):
    syntax_path = get_generated_syntax_path()

    with open(syntax_path, "w", encoding="utf-8") as file:
        file.write(generate_syntax())

    relative_path = "Packages/User/" + os.path.basename(syntax_path)

    def apply_syntax():
        for current_view in get_all_views():
            if current_view.is_valid():
                current_view.set_syntax_file(relative_path)

    sublime.set_timeout(apply_syntax, 500)

    return syntax_path


def load_blocks(view):

    document_key = get_document_key(view)

    if not document_key:
        return False

    store = read_central_store()

    if store is None:
        return False

    if document_key in store:

        data = store[document_key]

    else:

        sidecar_file = get_sidecar_file(view)

        if not sidecar_file or not os.path.exists(sidecar_file):
            return False

        try:

            with open(sidecar_file, "r", encoding="utf-8") as file:
                data = json.load(file)

        except (OSError, json.JSONDecodeError) as error:

            sublime.status_message(
                f"Could not load code blocks: {error}"
            )

            return False

        if not isinstance(data, dict):
            return False

        if data.get("version") != SIDECAR_VERSION:
            return False

        store[document_key] = data

        if not write_central_store(store):
            return False

    if not isinstance(data, dict):
        return False

    if data.get("version") != SIDECAR_VERSION:
        return False

    blocks = []

    for block in data.get("blocks", []):

        if not isinstance(block, dict):
            continue

        if not all(key in block for key in ("id", "language", "scope")):
            continue

        blocks.append({
            "id": block["id"],
            "language": block["language"],
            "scope": block["scope"],
            "region_key": create_region_key(block["id"])
        })

    view.settings().set(BLOCKS_SETTING, blocks)

    refresh_block_regions(view)
    write_generated_syntax(view)

    return True


class CreateCodeBlockCommand(sublime_plugin.TextCommand):

    def run(self, edit):
        selections = [
            region for region in self.view.sel()
            if not region.empty()
        ]

        if not selections:
            sublime.error_message(
                "Select the text you want to turn into a code block."
            )
            return

        self.selected_region = sublime.Region(
            selections[0].begin(),
            selections[0].end()
        )

        window = self.view.window()

        if window is None:
            return

        window.show_quick_panel(
            [language["name"] for language in LANGUAGES],
            self.on_language_selected
        )

    def on_language_selected(self, index):
        if index < 0:
            return

        language = LANGUAGES[index]

        self.view.run_command(
            "insert_code_block_markers",
            {
                "start": self.selected_region.begin(),
                "end": self.selected_region.end(),
                "language": language["name"],
                "scope": language["scope"]
            }
        )


class InsertCodeBlockMarkersCommand(sublime_plugin.TextCommand):

    def run(self, edit, start, end, language, scope):
        block_id = create_block_id()

        start_marker = make_marker(block_id, True)
        end_marker = make_marker(block_id, False)

        self.view.insert(edit, end, end_marker)
        self.view.insert(edit, start, start_marker)

        blocks = list(get_blocks(self.view))

        blocks.append({
            "id": block_id,
            "language": language,
            "scope": scope,
            "region_key": create_region_key(block_id)
        })

        self.view.settings().set(BLOCKS_SETTING, blocks)

        refresh_block_regions(self.view)
        write_generated_syntax(self.view)
        save_blocks(self.view)

        sublime.status_message(
            language + " code block created."
        )


class ExtendCodeBlockCommand(sublime_plugin.TextCommand):

    def run(self, edit):
        selections = [
            region for region in self.view.sel()
            if not region.empty()
        ]

        if not selections:
            sublime.error_message(
                "Select the additional text you want to include."
            )
            return

        selection = selections[0]
        candidates = []

        for block in get_blocks(self.view):
            markers = find_block_markers(self.view, block)

            if markers is None:
                continue

            start_marker, end_marker = markers

            if selection.end() <= start_marker.begin():
                gap = self.view.substr(
                    sublime.Region(
                        selection.end(),
                        start_marker.begin()
                    )
                )

                if not gap.strip():
                    candidates.append({
                        "block": block,
                        "side": "before"
                    })

            elif selection.begin() >= end_marker.end():
                gap = self.view.substr(
                    sublime.Region(
                        end_marker.end(),
                        selection.begin()
                    )
                )

                if not gap.strip():
                    candidates.append({
                        "block": block,
                        "side": "after"
                    })

        if not candidates:
            sublime.error_message(
                "The selected text must be adjacent to a code block. "
                "Whitespace between the selection and block is allowed."
            )
            return

        self.selection_start = selection.begin()
        self.selection_end = selection.end()
        self.candidates = candidates

        if len(candidates) == 1:
            self.extend_block(0)
            return

        labels = [
            candidate["block"]["language"]
            + " — "
            + candidate["side"]
            for candidate in candidates
        ]

        self.view.window().show_quick_panel(
            labels,
            self.extend_block
        )

    def extend_block(self, index):
        if index < 0:
            return

        candidate = self.candidates[index]

        self.view.run_command(
            "extend_code_block_region",
            {
                "block_id": candidate["block"]["id"],
                "start": self.selection_start,
                "end": self.selection_end,
                "side": candidate["side"]
            }
        )


class ExtendCodeBlockRegionCommand(sublime_plugin.TextCommand):

    def run(self, edit, block_id, start, end, side):
        block = next(
            (
                item for item in get_blocks(self.view)
                if item["id"] == block_id
            ),
            None
        )

        if block is None:
            sublime.error_message("Code block not found.")
            return

        markers = find_block_markers(self.view, block)

        if markers is None:
            sublime.error_message("Code block boundaries not found.")
            return

        start_marker, end_marker = markers

        start_length = start_marker.size()
        end_length = end_marker.size()

        if side == "before":
            gap = self.view.substr(
                sublime.Region(end, start_marker.begin())
            )

            if end > start_marker.begin() or gap.strip():
                sublime.error_message(
                    "The selected text is no longer adjacent to the block."
                )
                return

            new_start = start
            new_end = end_marker.begin() - start_length

        elif side == "after":
            gap = self.view.substr(
                sublime.Region(end_marker.end(), start)
            )

            if start < end_marker.end() or gap.strip():
                sublime.error_message(
                    "The selected text is no longer adjacent to the block."
                )
                return

            new_start = start_marker.begin()
            new_end = end - start_length - end_length

        else:
            return

        self.view.erase(edit, end_marker)
        self.view.erase(edit, start_marker)

        self.view.insert(
            edit,
            new_end,
            make_marker(block_id, False)
        )

        self.view.insert(
            edit,
            new_start,
            make_marker(block_id, True)
        )

        refresh_block_regions(self.view)
        write_generated_syntax(self.view)
        save_blocks(self.view)

        sublime.status_message(
            block["language"] + " code block extended."
        )


class ChangeCodeBlockLanguageCommand(sublime_plugin.TextCommand):

    def run(self, edit):
        selections = list(self.view.sel())

        if not selections:
            sublime.error_message(
                "Place your cursor inside a code block."
            )
            return

        selection = selections[0]
        candidates = []

        for block in get_blocks(self.view):
            markers = find_block_markers(self.view, block)

            if markers is None:
                continue

            start_marker, end_marker = markers

            if (
                start_marker.end() <= selection.begin()
                and selection.end() <= end_marker.begin()
            ):
                candidates.append(block)

        if not candidates:
            sublime.error_message(
                "Place your cursor or selection inside a code block."
            )
            return

        if len(candidates) > 1:
            sublime.error_message(
                "More than one code block was found at this position."
            )
            return

        self.block_id = candidates[0]["id"]

        window = self.view.window()

        if window is None:
            return

        window.show_quick_panel(
            [language["name"] for language in LANGUAGES],
            self.on_language_selected
        )

    def on_language_selected(self, index):
        if index < 0:
            return

        language = LANGUAGES[index]

        blocks = list(get_blocks(self.view))
        updated_blocks = []

        for block in blocks:
            if block["id"] == self.block_id:
                updated_block = dict(block)
                updated_block["language"] = language["name"]
                updated_block["scope"] = language["scope"]
                updated_blocks.append(updated_block)
            else:
                updated_blocks.append(block)

        self.view.settings().set(
            BLOCKS_SETTING,
            updated_blocks
        )

        refresh_block_regions(self.view)
        write_generated_syntax(self.view)
        save_blocks(self.view)

        sublime.status_message(
            "Code block language changed to "
            + language["name"]
            + "."
        )

class RemoveCodeBlockCommand(sublime_plugin.TextCommand):

    def run(self, edit):
        selections = list(self.view.sel())

        if not selections:
            sublime.error_message(
                "Place your cursor inside a code block."
            )
            return

        selection = selections[0]
        candidates = []

        for block in get_blocks(self.view):
            markers = find_block_markers(self.view, block)

            if markers is None:
                continue

            start_marker, end_marker = markers

            if (
                start_marker.end() <= selection.begin()
                and selection.end() <= end_marker.begin()
            ):
                candidates.append(block)

        if not candidates:
            sublime.error_message(
                "Place your cursor or selection inside a code block."
            )
            return

        if len(candidates) > 1:
            sublime.error_message(
                "More than one code block was found at this position."
            )
            return

        block = candidates[0]

        markers = find_block_markers(self.view, block)

        if markers is None:
            sublime.error_message("Code block boundaries not found.")
            return

        start_marker, end_marker = markers

        self.view.erase(edit, end_marker)
        self.view.erase(edit, start_marker)

        blocks = [
            item for item in get_blocks(self.view)
            if item["id"] != block["id"]
        ]

        self.view.settings().set(BLOCKS_SETTING, blocks)

        self.view.erase_regions(block["region_key"])

        refresh_block_regions(self.view)
        write_generated_syntax(self.view)
        save_blocks(self.view)

        sublime.status_message(
            block["language"] + " code block removed."
        )
        
class MigrateLegacyCodeBlocksCommand(sublime_plugin.TextCommand):

    def run(self, edit, blocks):
        migrated = []

        for block in blocks:
            start = block.get("start")
            end = block.get("end")

            if not isinstance(start, int) or not isinstance(end, int):
                continue

            if start < 0 or end <= start or end > self.view.size():
                continue

            block_id = create_block_id()

            migrated.append({
                "id": block_id,
                "language": block["language"],
                "scope": block["scope"],
                "region_key": create_region_key(block_id),
                "start": start,
                "end": end
            })

        migrated.sort(
            key=lambda block: block["start"],
            reverse=True
        )

        for block in migrated:
            start_marker = make_marker(block["id"], True)
            end_marker = make_marker(block["id"], False)

            self.view.insert(edit, block["end"], end_marker)
            self.view.insert(edit, block["start"], start_marker)

        restored = [
            {
                "id": block["id"],
                "language": block["language"],
                "scope": block["scope"],
                "region_key": block["region_key"]
            }
            for block in migrated
        ]

        self.view.settings().set(BLOCKS_SETTING, restored)

        refresh_block_regions(self.view)
        write_generated_syntax(self.view)
        save_blocks(self.view)

        sublime.status_message(
            str(len(restored)) + " legacy code block(s) migrated."
        )


class CodeBlockPersistenceListener(sublime_plugin.EventListener):

    def on_post_save(self, view):
        if get_blocks(view):
            save_blocks(view)

    def on_load(self, view):
        def restore_blocks():
            if not view.is_valid():
                return

            load_blocks(view)
            write_generated_syntax(view)

        sublime.set_timeout(restore_blocks, 500)
        
    def on_close(self, view):
        sublime.set_timeout(
            lambda: write_generated_syntax(),
            500
    )

class RepairIncompletePhpBlocksCommand(sublime_plugin.TextCommand):

    def run(self, edit):
        blocks = get_blocks(self.view)
        incomplete_blocks = []
        markers_to_remove = []

        for block in blocks:
            if block["language"] != "PHP":
                continue

            start_marker = make_marker(block["id"], True)
            end_marker = make_marker(block["id"], False)

            start_region = self.view.find(start_marker, 0)
            end_region = self.view.find(end_marker, 0)

            start_exists = start_region.begin() >= 0
            end_exists = end_region.begin() >= 0

            if start_exists and not end_exists:
                incomplete_blocks.append(block)
                markers_to_remove.append(start_region)

        if not incomplete_blocks:
            sublime.status_message(
                "No incomplete PHP code blocks found."
            )
            return

        markers_to_remove.sort(
            key=lambda region: region.begin(),
            reverse=True
        )

        for region in markers_to_remove:
            self.view.erase(edit, region)

        incomplete_ids = {
            block["id"] for block in incomplete_blocks
        }

        remaining_blocks = [
            block for block in blocks
            if block["id"] not in incomplete_ids
        ]

        for block in incomplete_blocks:
            self.view.erase_regions(block["region_key"])

        self.view.settings().set(
            BLOCKS_SETTING,
            remaining_blocks
        )

        refresh_block_regions(self.view)
        write_generated_syntax(self.view)
        save_blocks(self.view)

        sublime.status_message(
            str(len(incomplete_blocks))
            + " incomplete PHP code block entries repaired."
        )
        
def plugin_loaded():

    def initialize():
        for view in get_all_views():
            if not view.is_valid() or view.is_loading():
                continue

            load_blocks(view)

        write_generated_syntax()

    sublime.set_timeout(initialize, 1000)