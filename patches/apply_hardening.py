#!/usr/bin/env python3
"""Apply Mohammad's hardened-fork changes to a Zendia checkout.

Usage:
    python3 apply_hardening.py [--check] [repo_root]

--check only verifies every anchor exists (read-only). Without it, files are
edited in place. Every edit fails loudly if its anchor is missing, so an
upstream change can never silently un-harden the fork.

What it does (see Zendia/HARDENED.md):
  * AI hard-disable: AgentAdapter::start() always errors (single spawn
    chokepoint), restart is a no-op, AgentServer removed from the Cargo
    workspace and from all packaging binary lists, AI toolbar/panel/menu/
    palette/settings contributions removed.
  * Updater: auto-install default OFF, periodic scheduler removed (manual
    check only), ZENDIA_UPDATE_FEED_URL env override removed, feed and
    manual-download URLs point at MadaraSoS/zendia-desktop.
  * Search suggestions default OFF; WebChat Ask menu default OFF.
Torrent and extensions are untouched.
"""
import re
import sys
from pathlib import Path

ROOT = Path(sys.argv[-1]) if len(sys.argv) > 1 and not sys.argv[-1].startswith("-") else Path.cwd()
CHECK = "--check" in sys.argv
failures = []
applied = []


def edit(rel, fn, label):
    path = ROOT / rel
    if not path.is_file():
        failures.append(f"{label}: missing file {rel}")
        return
    text = path.read_text(encoding="utf-8")
    new, ok = fn(text)
    if not ok:
        failures.append(f"{label}: anchor not found in {rel}")
        return
    applied.append(f"{label} ({rel})")
    if not CHECK and new != text:
        path.write_text(new, encoding="utf-8")


def replace(old, new, count=1):
    def fn(text):
        if text.count(old) < count:
            return text, False
        return text.replace(old, new, count), True
    return fn


def delete_lines_containing(needle, min_count=1):
    def fn(text):
        lines = text.splitlines(keepends=True)
        kept = [l for l in lines if needle not in l]
        return "".join(kept), (len(lines) - len(kept)) >= min_count
    return fn


def delete_block(marker, opener):
    """Delete the brace-balanced block starting at `opener` line that
    contains `marker` within its first 3 lines."""
    def fn(text):
        idx = text.find(marker)
        if idx == -1:
            return text, False
        start = text.rfind(opener, 0, idx)
        if start == -1:
            return text, False
        # back up to line start
        start = text.rfind("\n", 0, start) + 1
        depth = 0
        i = text.find("{", start)
        if i == -1:
            return text, False
        j = i
        while j < len(text):
            if text[j] == "{":
                depth += 1
            elif text[j] == "}":
                depth -= 1
                if depth == 0:
                    break
            j += 1
        end = j + 1
        if text[end:end + 1] == ",":
            end += 1
        if text[end:end + 1] == "\n":
            end += 1
        return text[:start] + text[end:], True
    return fn


def compose(*fns):
    def fn(text):
        for f in fns:
            text, ok = f(text)
            if not ok:
                return text, False
        return text, True
    return fn


# --- 1. AI: spawn chokepoint + restart no-op -------------------------------
edit("Zendia/UI/Freya/src/agents.rs", compose(
    replace(
        "    pub fn start(self: &Arc<Self>) -> Result<(), String> {\n        self.stop_child(false);",
        "    pub fn start(self: &Arc<Self>) -> Result<(), String> {\n"
        "        // Hardened fork: AI features are disabled; never spawn AgentServer.\n"
        "        return Err(\"AI features are disabled in this build\".to_string());\n"
        "        #[allow(unreachable_code)]\n        self.stop_child(false);",
    ),
    replace(
        "    fn restart_service(&self) -> CommandResult {\n        self.stop_child(false);",
        "    fn restart_service(&self) -> CommandResult {\n"
        "        // Hardened fork: AI disabled; restart is a no-op.\n        return Ok(());\n"
        "        #[allow(unreachable_code)]\n        self.stop_child(false);",
    ),
), "AI spawn guard")

# --- 2. AI: remove AgentServer from workspace + packaging -------------------
edit("Zendia/Cargo.toml", delete_lines_containing('"Services/AgentServer"'), "workspace member")
edit("Zendia/Meta/packaging/linux.py", delete_lines_containing('"zendia-agent-server"'), "linux packaging")
edit("Zendia/Meta/packaging/windows.py", delete_lines_containing('"zendia-agent-server.exe"'), "windows packaging")
edit("Zendia/Meta/packaging/macos.py", delete_lines_containing('"zendia-agent-server"'), "macos packaging")

# --- 3. AI: remove UI contributions -----------------------------------------
edit("Zendia/Libraries/BrowserCore/src/stub.rs", compose(
    delete_block('ContributionId::new("zendia.agents")', "ToolbarItem {"),
    delete_block('ContributionId::new("zendia.chat")', "ToolbarItem {"),
    delete_block('ContributionId::new("zendia.webchat")', "ToolbarItem {"),
    lambda text: (
        re.sub(r"side_panels: vec!\[.*?\n        \],",
               "side_panels: Vec::new(), // hardened: no AI panels",
               text, count=1, flags=re.S),
        bool(re.search(r"side_panels: vec!\[.*?\n        \],", text, flags=re.S)),
    ),
), "toolbar/panel contributions")

edit("Zendia/UI/Freya/src/ui/panels/mod.rs", replace(
    """    let mut candidate_ids: Vec<(SidePanelId, String)> = vec![
        (SidePanelId::new(AGENT_PANEL_ID), "Agent panel".to_string()),
        (SidePanelId::new(AGENTS_PANEL_ID), "Agents panel".to_string()),
        (SidePanelId::new(WEBCHAT_PANEL_ID), "Web chat panel".to_string()),
    ];""",
    "    // Hardened fork: no AI slide-edge handles.\n"
    "    let mut candidate_ids: Vec<(SidePanelId, String)> = Vec::new();",
), "slide-edge handles")

edit("Zendia/Libraries/BrowserCore/src/menus.rs", replace(
    """    entries.extend(builtin_page_context_entries_for_site(
        chat_sites,
        chat_site_id,
        chat_site_name,
    ));
    entries
}""",
    """    entries.extend(builtin_page_context_entries_for_site(
        chat_sites,
        chat_site_id,
        chat_site_name,
    ));
    // Hardened fork: no AI Ask / Mention menu entries, regardless of settings.
    entries.retain(|e| {
        !e.command.starts_with("agent.")
            && !e.command.starts_with("webchat.")
            && !e.id.as_str().starts_with("zendia.tab.ask")
            && !e.id.as_str().starts_with("zendia.page.ask")
    });
    entries
}""",
), "context menus")

def delete_call(marker, opener):
    def fn(text):
        idx = text.find(marker)
        if idx == -1:
            return text, False
        start = text.rfind(opener, 0, idx)
        if start == -1:
            return text, False
        start = text.rfind("\n", 0, start) + 1
        depth = 0
        j = text.find("(", start)
        while j < len(text):
            if text[j] == "(":
                depth += 1
            elif text[j] == ")":
                depth -= 1
                if depth == 0:
                    break
            j += 1
        end = j + 1
        if text[end:end + 1] == ",":
            end += 1
        if text[end:end + 1] == "\n":
            end += 1
        return text[:start] + text[end:], True
    return fn


edit("Zendia/Libraries/BrowserCore/src/address_bar.rs", compose(
    delete_call('"zendia.palette.toggle_chat"', "palette_entry("),
    delete_call('"zendia.palette.toggle_agents"', "palette_entry("),
    delete_call('"zendia.palette.toggle_webchat"', "palette_entry("),
), "command palette")

edit("Zendia/Libraries/BrowserCore/src/settings.rs", compose(
    replace("        Self::Vim,\n        Self::Agents,\n        Self::WebChat,\n        Self::Downloads,",
            "        Self::Vim,\n        Self::Downloads,"),
    replace("pub const ZENDIA_GROUPS: &'static [Self] = &[Self::Vim, Self::Agents, Self::WebChat, Self::Downloads];",
            "pub const ZENDIA_GROUPS: &'static [Self] = &[Self::Vim, Self::Downloads];"),
    replace("search_suggestions_enabled: true,", "search_suggestions_enabled: false,"),
    replace("updates_auto_install: true,", "updates_auto_install: false,"),
    replace("webchat_ask_menu: true,", "webchat_ask_menu: false,"),
), "settings groups + defaults")

edit("Zendia/Libraries/BrowserCore/src/modules.rs",
     delete_lines_containing("ServiceId::AgentServer,"), "managed services list")

# --- 4. Updater: manual-only, no env override, fork feed --------------------
edit("Zendia/Libraries/BrowserCore/src/updater.rs", compose(
    replace("https://github.com/Planckify-Labs/zendia-desktop/releases/latest/download/update-feed.json",
            "https://github.com/MadaraSoS/zendia-desktop/releases/latest/download/update-feed.json"),
    replace('pub const DEFAULT_MANUAL_DOWNLOAD_URL: &str = "https://github.com/Planckify-Labs/zendia-desktop/releases";',
            'pub const DEFAULT_MANUAL_DOWNLOAD_URL: &str = "https://github.com/MadaraSoS/zendia-desktop/releases";'),
    replace('pub const DEFAULT_RELEASE_NOTES_URL: &str = "https://github.com/Planckify-Labs/zendia-desktop/releases";',
            'pub const DEFAULT_RELEASE_NOTES_URL: &str = "https://github.com/MadaraSoS/zendia-desktop/releases";'),
    replace("""    if let Ok(url) = std::env::var("ZENDIA_UPDATE_FEED_URL") {
        let trimmed = url.trim();
        return (!trimmed.is_empty()).then(|| trimmed.to_string());
    }
""", "    // Hardened fork: ZENDIA_UPDATE_FEED_URL env override removed.\n"),
), "updater feed/env")

edit("Zendia/UI/Freya/src/updater.rs", replace(
    """    if !should_schedule {
        return;
    }""",
    """    // Hardened fork: no periodic update scheduler. Updates are checked
    // only when the user asks (About -> Check for updates), and
    // auto-install defaults to off.
    let _ = should_schedule;
    return;
    #[allow(unreachable_code)]
    if !should_schedule {
        return;
    }""",
), "periodic update scheduler removed")

print(("CHECK " if CHECK else "") + f"root={ROOT}")
for a in applied:
    print("  ok:", a)
for f in failures:
    print("  FAIL:", f)
sys.exit(1 if failures else 0)
