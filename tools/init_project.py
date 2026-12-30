#!/usr/bin/env python3
"""Initialize a new Qt project copied from OpenCode-Qt.

Extracts default values from the project folder and Git settings, shows a
simple Tkinter GUI for edits, previews planned changes, and replaces the
template placeholders in file contents, file names, and directory names.

Standard-library only. Preserves exact file line endings (CRLF/LF) and skips
this script, binary files, .git/, build/, and .opencode/node_modules/.
"""

from __future__ import annotations

import getpass
import os
import re
import subprocess
import sys
from pathlib import Path

try:
    import tkinter as tk
    from tkinter import filedialog, messagebox, scrolledtext, ttk
except ImportError:
    print(
        "ERROR: tkinter is not available. On Ubuntu/Debian install it with:\n"
        "  sudo apt install python3-tk",
        file=sys.stderr,
    )
    raise SystemExit(1)

SCRIPT_PATH = Path(__file__).resolve()

SKIP_DIR_NAMES = {".git", "build", "out", "__pycache__", ".vs", ".qtcreator"}
SKIP_BINARY_EXTS = {
    ".png", ".jpg", ".jpeg", ".gif", ".bmp", ".ico", ".icns", ".webp",
    ".exe", ".dll", ".so", ".dylib", ".a", ".lib", ".obj", ".o", ".pdb",
    ".dmg", ".run", ".zip", ".tar", ".gz", ".7z", ".pdf",
}

PLACEHOLDERS = [
    ("<APP_NAME>", "App Name (target / project)"),
    ("<APP_BINARY>", "Binary Name (exe / desktop)"),
    ("<APP_BUNDLE_ID>", "Bundle / Component ID"),
    ("<APP_DISPLAY_NAME>", "Display Name"),
    ("<APP_ENV_PREFIX>", "Env Var Prefix (no trailing _)"),
    ("<GITHUB_OWNER>", "GitHub Owner / Org"),
    ("<COPYRIGHT_OWNER>", "Copyright Owner"),
]


def run_git(root: Path, *args: str) -> str:
    """Run a read-only git command and return stdout, or empty string."""
    try:
        result = subprocess.run(
            ["git", "-C", str(root), *args],
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return ""
    return result.stdout.strip() if result.returncode == 0 else ""


def split_words(name: str) -> list[str]:
    """Split a project folder or CamelCase name into words."""
    tokens = [t for t in re.split(r"[^A-Za-z0-9]+", name) if t]
    words: list[str] = []
    for token in tokens:
        expanded = re.sub(
            r"(?<=[a-z0-9])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z])", " ", token
        )
        words.extend(expanded.split())
    return words or ["MyApp"]


def derive_from_app_name(
    app_name: str, github_owner: str
) -> dict[str, str]:
    """Derive dependent placeholders from <APP_NAME> and <GITHUB_OWNER>."""
    words = split_words(app_name)
    binary = re.sub(r"[^a-z0-9]", "", app_name.lower()) or "myapp"
    display = " ".join(
        w if (w.isupper() and len(w) > 1) else w[:1].upper() + w[1:]
        for w in words
    )
    env_prefix = "_".join(w.upper() for w in words)
    env_prefix = re.sub(r"[^A-Z0-9_]", "", env_prefix).strip("_") or "MYAPP"
    owner_slug = re.sub(r"[^a-z0-9]", "", github_owner.lower()) or "example"
    bundle_id = f"com.{owner_slug}.{binary}"
    return {
        "<APP_BINARY>": binary,
        "<APP_DISPLAY_NAME>": display,
        "<APP_ENV_PREFIX>": env_prefix,
        "<APP_BUNDLE_ID>": bundle_id,
    }


def extract_defaults(root: Path) -> dict[str, str]:
    """Extract default placeholder values from folder name and Git config."""
    raw_name = root.name.strip() or "MyApp"
    tokens = [t for t in re.split(r"[^A-Za-z0-9]+", raw_name) if t]
    app_name = "".join(t[:1].upper() + t[1:] for t in tokens) or "MyApp"
    if not app_name[0].isalpha():
        app_name = "App" + app_name

    git_user = run_git(root, "config", "user.name")
    remote_url = run_git(root, "remote", "get-url", "origin")
    github_owner = ""
    match = re.search(r"github\.com[:/]([^/\s]+)/", remote_url, re.IGNORECASE)
    if match:
        github_owner = match.group(1)
    elif git_user:
        github_owner = re.sub(r"[^A-Za-z0-9-]", "", git_user.replace(" ", "-"))
    github_owner = github_owner or "my-org"

    try:
        os_user = getpass.getuser()
    except OSError:
        os_user = ""
    copyright_owner = git_user or os_user or "Your Name"

    derived = derive_from_app_name(app_name, github_owner)
    return {
        "<APP_NAME>": app_name,
        "<APP_BINARY>": derived["<APP_BINARY>"],
        "<APP_BUNDLE_ID>": derived["<APP_BUNDLE_ID>"],
        "<APP_DISPLAY_NAME>": derived["<APP_DISPLAY_NAME>"],
        "<APP_ENV_PREFIX>": derived["<APP_ENV_PREFIX>"],
        "<GITHUB_OWNER>": github_owner,
        "<COPYRIGHT_OWNER>": copyright_owner,
    }


def validate_values(values: dict[str, str]) -> list[str]:
    """Return a list of validation error messages (empty when valid)."""
    errors: list[str] = []
    for key, label in PLACEHOLDERS:
        val = values[key]
        if not val:
            errors.append(f"{label} ({key}) must not be empty.")
        elif "<" in val or ">" in val:
            errors.append(f"{label} ({key}) must not contain '<' or '>'.")

    if values["<APP_NAME>"] and not re.fullmatch(
        r"[A-Za-z][A-Za-z0-9_-]*", values["<APP_NAME>"]
    ):
        errors.append("<APP_NAME> must start with a letter and use A-Z, a-z, 0-9, _, -.")

    if values["<APP_BINARY>"] and not re.fullmatch(
        r"[A-Za-z0-9][A-Za-z0-9._-]*", values["<APP_BINARY>"]
    ):
        errors.append("<APP_BINARY> must use only A-Z, a-z, 0-9, ., _, -.")

    if values["<APP_BUNDLE_ID>"] and not re.fullmatch(
        r"[A-Za-z0-9][A-Za-z0-9._-]*", values["<APP_BUNDLE_ID>"]
    ):
        errors.append("<APP_BUNDLE_ID> must use only A-Z, a-z, 0-9, ., _, -.")

    if values["<APP_ENV_PREFIX>"] and not re.fullmatch(
        r"[A-Z][A-Z0-9_]*", values["<APP_ENV_PREFIX>"]
    ):
        errors.append("<APP_ENV_PREFIX> must start with A-Z and use only A-Z, 0-9, _.")

    if values["<GITHUB_OWNER>"] and not re.fullmatch(
        r"[A-Za-z0-9][A-Za-z0-9._-]*", values["<GITHUB_OWNER>"]
    ):
        errors.append("<GITHUB_OWNER> must use only A-Z, a-z, 0-9, ., _, -.")

    return errors


def replace_all(text: str, values: dict[str, str]) -> tuple[str, int]:
    """Replace all placeholder tokens and return (new_text, replacement_count)."""
    count = 0
    # Longest key first to stay safe against overlapping tokens.
    for key in sorted(values, key=len, reverse=True):
        hits = text.count(key)
        if hits:
            text = text.replace(key, values[key])
            count += hits
    return text, count


def is_probably_binary(path: Path, raw: bytes) -> bool:
    if path.suffix.lower() in SKIP_BINARY_EXTS:
        return True
    return b"\x00" in raw[:8192]


def iter_project_paths(root: Path) -> tuple[list[Path], list[Path]]:
    """Return (files, dirs) under root, skipping ignored directories and self."""
    files: list[Path] = []
    dirs: list[Path] = []
    for dirpath, dirnames, filenames in os.walk(root, topdown=True):
        current = Path(dirpath)
        rel_dir = current.relative_to(root)
        if rel_dir.parts == (".opencode",):
            dirnames[:] = [
                d for d in dirnames if d not in {"node_modules", "plugins"}
            ]
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIR_NAMES)
        for dname in dirnames:
            dirs.append(current / dname)
        for fname in sorted(filenames):
            fpath = current / fname
            if fpath.resolve() == SCRIPT_PATH:
                continue
            files.append(fpath)
    return files, dirs


def plan_changes(
    root: Path, values: dict[str, str]
) -> tuple[list[tuple[Path, int, bytes]], list[tuple[Path, Path]], list[str]]:
    """Compute content edits and bottom-up renames without writing anything."""
    files, dirs = iter_project_paths(root)
    content_edits: list[tuple[Path, int, bytes]] = []
    renames: list[tuple[Path, Path]] = []
    errors: list[str] = []

    for fpath in files:
        try:
            raw = fpath.read_bytes()
        except OSError as exc:
            errors.append(f"Cannot read {fpath}: {exc}")
            continue
        if not is_probably_binary(fpath, raw):
            try:
                text = raw.decode("utf-8")
            except UnicodeDecodeError:
                pass
            else:
                new_text, count = replace_all(text, values)
                if count > 0:
                    content_edits.append((fpath, count, new_text.encode("utf-8")))

    # Plan renames bottom-up so child paths stay valid when parents rename.
    rename_candidates = sorted(
        files + dirs, key=lambda p: len(p.parts), reverse=True
    )
    planned_targets: set[Path] = set()
    for path in rename_candidates:
        new_name, count = replace_all(path.name, values)
        if count == 0 or new_name == path.name:
            continue
        target = path.with_name(new_name)
        if target.exists() and target.resolve() != path.resolve():
            errors.append(f"Rename conflict: {path} -> {target} already exists.")
            continue
        if target in planned_targets:
            errors.append(f"Rename conflict: two items map to {target}.")
            continue
        planned_targets.add(target)
        renames.append((path, target))

    return content_edits, renames, errors


def apply_changes(
    content_edits: list[tuple[Path, int, bytes]],
    renames: list[tuple[Path, Path]],
) -> None:
    """Write content edits first, then rename files and directories."""
    for fpath, _count, new_raw in content_edits:
        fpath.write_bytes(new_raw)
    for src, dst in renames:
        src.rename(dst)


def default_project_root() -> Path:
    candidate = SCRIPT_PATH.parent.parent
    if SCRIPT_PATH.parent.name == "tools" and (candidate / "CMakeLists.txt").is_file():
        return candidate
    return Path.cwd().resolve()


class InitProjectApp:
    def __init__(self, root_window: tk.Tk, start_root: Path) -> None:
        self.win = root_window
        self.win.title("OpenCode-Qt Project Initializer")
        self.win.minsize(760, 560)

        self.root_var = tk.StringVar(value=str(start_root))
        self.vars: dict[str, tk.StringVar] = {
            key: tk.StringVar() for key, _ in PLACEHOLDERS
        }

        self._build_ui()
        self.load_defaults()

    def _build_ui(self) -> None:
        frame = ttk.Frame(self.win, padding=12)
        frame.pack(fill=tk.BOTH, expand=True)
        frame.columnconfigure(1, weight=1)
        frame.rowconfigure(len(PLACEHOLDERS) + 3, weight=1)

        # Project folder row
        ttk.Label(frame, text="Project Folder:").grid(
            row=0, column=0, sticky=tk.W, pady=(0, 8), padx=(0, 8)
        )
        ttk.Entry(frame, textvariable=self.root_var).grid(
            row=0, column=1, sticky=tk.EW, pady=(0, 8)
        )
        ttk.Button(frame, text="Browse...", command=self.browse_folder).grid(
            row=0, column=2, sticky=tk.E, pady=(0, 8), padx=(8, 0)
        )

        # Placeholder input rows
        for idx, (key, label) in enumerate(PLACEHOLDERS, start=1):
            ttk.Label(frame, text=f"{label}\n{key}").grid(
                row=idx, column=0, sticky=tk.W, pady=3, padx=(0, 8)
            )
            ttk.Entry(frame, textvariable=self.vars[key]).grid(
                row=idx, column=1, columnspan=2, sticky=tk.EW, pady=3
            )

        # Action buttons
        btn_row = ttk.Frame(frame)
        btn_row.grid(
            row=len(PLACEHOLDERS) + 1,
            column=0,
            columnspan=3,
            sticky=tk.EW,
            pady=(10, 6),
        )
        ttk.Button(
            btn_row, text="Reload Defaults", command=self.load_defaults
        ).pack(side=tk.LEFT, padx=(0, 6))
        ttk.Button(
            btn_row, text="Derive from App Name", command=self.derive_fields
        ).pack(side=tk.LEFT, padx=(0, 6))
        ttk.Button(btn_row, text="Preview", command=self.preview).pack(
            side=tk.LEFT, padx=(0, 6)
        )
        ttk.Button(btn_row, text="Apply", command=self.apply).pack(
            side=tk.LEFT, padx=(0, 6)
        )
        ttk.Button(btn_row, text="Close", command=self.win.destroy).pack(
            side=tk.RIGHT
        )

        ttk.Label(frame, text="Log / Preview:").grid(
            row=len(PLACEHOLDERS) + 2,
            column=0,
            columnspan=3,
            sticky=tk.W,
            pady=(4, 2),
        )
        self.log = scrolledtext.ScrolledText(
            frame, height=12, state=tk.DISABLED, wrap=tk.NONE
        )
        self.log.grid(
            row=len(PLACEHOLDERS) + 3,
            column=0,
            columnspan=3,
            sticky=tk.NSEW,
        )

    def write_log(self, lines: list[str]) -> None:
        self.log.configure(state=tk.NORMAL)
        self.log.delete("1.0", tk.END)
        self.log.insert(tk.END, "\n".join(lines) + "\n")
        self.log.configure(state=tk.DISABLED)

    def current_root(self) -> Path | None:
        raw = self.root_var.get().strip()
        if not raw:
            messagebox.showerror("Invalid Folder", "Select a project folder.")
            return None
        path = Path(raw).expanduser().resolve()
        if not path.is_dir():
            messagebox.showerror("Invalid Folder", f"Folder not found:\n{path}")
            return None
        return path

    def current_values(self) -> dict[str, str]:
        values = {key: var.get().strip() for key, var in self.vars.items()}
        values["<APP_ENV_PREFIX>"] = values["<APP_ENV_PREFIX>"].rstrip("_")
        self.vars["<APP_ENV_PREFIX>"].set(values["<APP_ENV_PREFIX>"])
        return values

    def browse_folder(self) -> None:
        selected = filedialog.askdirectory(initialdir=self.root_var.get() or ".")
        if selected:
            self.root_var.set(selected)
            self.load_defaults()

    def load_defaults(self) -> None:
        root = self.current_root()
        if root is None:
            return
        defaults = extract_defaults(root)
        for key, val in defaults.items():
            self.vars[key].set(val)
        self.write_log([f"Loaded defaults for: {root}"])

    def derive_fields(self) -> None:
        app_name = self.vars["<APP_NAME>"].get().strip()
        owner = self.vars["<GITHUB_OWNER>"].get().strip() or "my-org"
        if not app_name:
            messagebox.showerror("Missing App Name", "Enter <APP_NAME> first.")
            return
        derived = derive_from_app_name(app_name, owner)
        for key, val in derived.items():
            self.vars[key].set(val)
        self.write_log(["Updated derived fields from <APP_NAME> and <GITHUB_OWNER>."])

    def _collect_plan(
        self,
    ) -> tuple[
        Path,
        dict[str, str],
        list[tuple[Path, int, bytes]],
        list[tuple[Path, Path]],
    ] | None:
        root = self.current_root()
        if root is None:
            return None
        values = self.current_values()
        val_errors = validate_values(values)
        if val_errors:
            self.write_log(["Validation errors:", *[f"  - {e}" for e in val_errors]])
            messagebox.showerror("Validation Error", "\n".join(val_errors))
            return None
        content_edits, renames, plan_errors = plan_changes(root, values)
        if plan_errors:
            self.write_log(["Errors found:", *[f"  - {e}" for e in plan_errors]])
            messagebox.showerror("Plan Error", "\n".join(plan_errors[:10]))
            return None
        return root, values, content_edits, renames

    def _format_plan(
        self,
        root: Path,
        content_edits: list[tuple[Path, int, bytes]],
        renames: list[tuple[Path, Path]],
    ) -> list[str]:
        total_hits = sum(count for _, count, _ in content_edits)
        lines = [
            f"Folder: {root}",
            f"Content edits: {len(content_edits)} file(s), {total_hits} replacement(s)",
            f"Renames: {len(renames)} item(s)",
            "",
        ]
        if content_edits:
            lines.append("Files to update:")
            for fpath, count, _ in content_edits:
                lines.append(f"  [{count:3d}] {fpath.relative_to(root)}")
            lines.append("")
        if renames:
            lines.append("Paths to rename (bottom-up):")
            for src, dst in renames:
                lines.append(
                    f"  {src.relative_to(root)}  ->  {dst.relative_to(root)}"
                )
        if not content_edits and not renames:
            lines.append("No placeholders found. No changes needed.")
        return lines

    def preview(self) -> None:
        plan = self._collect_plan()
        if plan is None:
            return
        root, _values, content_edits, renames = plan
        self.write_log(self._format_plan(root, content_edits, renames))

    def apply(self) -> None:
        plan = self._collect_plan()
        if plan is None:
            return
        root, _values, content_edits, renames = plan
        if not content_edits and not renames:
            self.write_log(["No placeholders found. No changes needed."])
            messagebox.showinfo("Done", "No placeholders found.")
            return
        summary = (
            f"Update {len(content_edits)} file(s) and rename {len(renames)} "
            f"path(s) in:\n{root}\n\nContinue?"
        )
        if not messagebox.askyesno("Confirm Changes", summary):
            return
        apply_changes(content_edits, renames)
        lines = ["Applied successfully!", ""] + self._format_plan(
            root, content_edits, renames
        )
        lines += [
            "",
            "Next steps:",
            "  1. Add a 256x256 PNG icon at Installer/Linux/<your-binary>.png",
            "  2. Review README.md and remove template-only notes if needed",
            "  3. Remove tools/init_project.py if you do not need it anymore",
        ]
        self.write_log(lines)
        messagebox.showinfo(
            "Done",
            f"Updated {len(content_edits)} file(s) and renamed {len(renames)} path(s).",
        )


def main() -> int:
    start_root = default_project_root()
    win = tk.Tk()
    InitProjectApp(win, start_root)
    win.mainloop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
