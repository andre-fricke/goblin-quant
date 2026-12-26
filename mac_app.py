"""macOS menu bar entry point. The UI runs in the default browser."""

import logging
import os
import queue
import shutil
import threading
import time
import sys
import tempfile
from pathlib import Path
from urllib.request import urlopen

import AppKit as kit
import Foundation
import ServiceManagement as sm
import certifi
import objc
import updater
import exchange
import credentials
import bridge

import goblinquant as g
from dashboard import Dashboard, DEFAULT_PORT, parse_port, saved_port
from keep_awake import KeepAwake

PORT_KEY = "DashboardPort"
AWAKE_KEY = "KeepMacAwakeOnAC"


def message(exc):
    if isinstance(exc, PermissionError):
        return "Cannot replace this copy. Move it to ~/Applications and reopen it."
    if isinstance(exc, ValueError):
        return str(exc)
    return f"{type(exc).__name__}. Check your network or see market.log. The current app is unchanged."


class GoblinQuantMenu(Foundation.NSObject):
    def install_(self, dashboard):
        self.dashboard = dashboard
        self.awake = KeepAwake()
        self.preferences = Foundation.NSUserDefaults.standardUserDefaults()
        self.keep_enabled = "--smoke-test" not in sys.argv and self.preferences.boolForKey_(AWAKE_KEY)
        self.item = kit.NSStatusBar.systemStatusBar().statusItemWithLength_(kit.NSVariableStatusItemLength)
        self.item.button().setTitle_("GQ")
        self.results = queue.SimpleQueue()
        self.updating = self.prompting = False
        self.available = None
        self.next_update = 0
        self.exchange = exchange.Exchange()
        self.badge = "…"
        self.badge_results = queue.SimpleQueue()
        self.sync_results = queue.SimpleQueue()
        self.sync_busy = self.configuring = False
        menu = kit.NSMenu.alloc().init()
        menu.setAutoenablesItems_(False)
        for title, action in [("GoblinQuant", None), ("Open Dashboard", "open:"),
                              ("Dashboard Port…", "dashboardPort:"),
                              ("Connect WoW Forever…","connectWoW:"),
                              ("GitHub Sync…","githubSync:"),
                              ("Copy Report", "copyReport:"), ("Check for Updates…", "update:"),
                              ("Keep Mac Awake", "toggleAwake:"),
                              ("Start at Login", "login:"), ("Quit GoblinQuant", "quit:")]:
            entry = menu.addItemWithTitle_action_keyEquivalent_(title, action, "")
            if action:
                entry.setTarget_(self)
            if action == "connectWoW:":
                self.wow_entry = entry
            elif action == "githubSync:":
                self.github_entry = entry
            elif action == "login:":
                self.login_entry = entry
            elif action == "dashboardPort:":
                self.port_entry = entry
                self.showPort()
            elif action == "toggleAwake:":
                self.awake_entry = entry
                entry.setToolTip_("Prevent idle sleep on AC power while GoblinQuant runs. The display can turn off.")
            elif action == "update:":
                self.update_entry = entry
            elif not action:
                entry.setEnabled_(False)
                self.info = entry
        self.item.setMenu_(menu)
        self.refresh_(None)
        self.timer = Foundation.NSTimer.scheduledTimerWithTimeInterval_target_selector_userInfo_repeats_(
            10.0, self, "refresh:", None, True)

        self.update_timer = Foundation.NSTimer.scheduledTimerWithTimeInterval_target_selector_userInfo_repeats_(
            1.0, self, "checkResults:", None, True)

    @objc.python_method
    def syncFiles(self):
        if self.sync_busy or self.configuring or "--smoke-test" in sys.argv:
            return
        root = self.preferences.stringForKey_("ForeverRoot")
        secret = credentials.token if self.preferences.boolForKey_("PrivateSync") else None
        self.sync_busy = True
        self.wow_entry.setEnabled_(False)
        self.github_entry.setEnabled_(False)

        def background():
            try:
                status = bridge.price_status(self.dashboard.path,self.dashboard.now())
                self.badge_results.put((status["badge"],status["title"]))
            except Exception:
                self.badge_results.put(("…","Price check unavailable"))
            try:
                result = self.exchange.run(self.dashboard.path, root, secret) if root or secret else ("Off","Off")
            except Exception:
                result = ("Check market database", "Waiting")
            self.sync_results.put(result)

        threading.Thread(target=background, daemon=True).start()

    @objc.python_method
    def configuration(self, title, detail, action, field=None):
        box = kit.NSAlert.alloc().init()
        box.setMessageText_(title)
        box.setInformativeText_(detail)
        for label in (action, "Cancel", "Disconnect"):
            box.addButtonWithTitle_(label)
        if field is not None:
            box.setAccessoryView_(field)
            box.window().setInitialFirstResponder_(field)
        kit.NSApplication.sharedApplication().activateIgnoringOtherApps_(True)
        return box.runModal() - kit.NSAlertFirstButtonReturn

    def connectWoW_(self, sender):
        self.configuring = True
        try:
            choice = self.configuration("Connect WoW Forever",
                "Close WoW first. Install and maintain the GoblinQuant addon in _forever_. "
                "Read saved price checks from one account. After Watchlist ready, log in "
                "and run /gq auto once at the EU PvP Horde AH. Disable in game with /gq off.",
                "Choose Folder…")
            if choice == 2:
                self.preferences.removeObjectForKey_("ForeverRoot")
            elif choice == 0:
                panel = kit.NSOpenPanel.openPanel()
                panel.setCanChooseDirectories_(True)
                panel.setCanChooseFiles_(False)
                panel.setAllowsMultipleSelection_(False)
                if panel.runModal() != kit.NSModalResponseOK:
                    return
                target = exchange.folder(Path(panel.URL().path()).resolve())
                exchange.install(target)
                self.preferences.setObject_forKey_(str(target.parents[2]), "ForeverRoot")
        except (OSError,exchange.Blocked) as exc:
            self.alert("Cannot connect", str(exc))
        finally:
            self.configuring = False
            self.exchange = exchange.Exchange()
            self.syncFiles()

    def githubSync_(self, sender):
        self.configuring = True
        try:
            field = kit.NSSecureTextField.alloc().initWithFrame_(((0,0),(340,24)))
            field.setPlaceholderString_("Fine-grained GitHub token")
            choice = self.configuration("GitHub Sync · "+exchange.REPO,
                "Upload simulation.txt and auction-house.json to this private repository. "
                "Includes budgets, price checks and estimates. Git retains prior versions. "
                "Use a token for this repository only with Contents read and write. "
                "Store it in Keychain. Disconnect removes it locally and stops uploads.",
                "Enable Sync",field)
            if choice == 2:
                self.preferences.setBool_forKey_(False, "PrivateSync")
                credentials.token("")
            elif choice == 0:
                value = str(field.stringValue()).strip()
                field.setStringValue_("")
                if not value.startswith("github_pat_") or not value.isascii() or not value.isprintable():
                    self.alert("Token required", "Use a fine-grained GitHub token.")
                    return
                credentials.token(value)
                self.preferences.setBool_forKey_(True, "PrivateSync")
        except exchange.Blocked as exc:
            self.alert("Keychain error", str(exc))
        finally:
            self.configuring = False
            self.exchange = exchange.Exchange()
            self.syncFiles()

    def toggleAwake_(self, sender):
        self.keep_enabled = not self.keep_enabled
        self.preferences.setBool_forKey_(self.keep_enabled, AWAKE_KEY)
        self.refreshAwake()

    @objc.python_method
    def refreshAwake(self):
        status = self.awake.refresh(self.keep_enabled)
        self.awake_entry.setState_(int(self.keep_enabled))
        self.awake_entry.setTitle_("Keep Mac Awake · " + status)

    def refresh_(self, sender):
        self.refreshAwake()
        service = sm.SMAppService.mainAppService()
        self.login_entry.setState_(int(service.status() == sm.SMAppServiceStatusEnabled))
        state = self.dashboard
        if state.busy:
            text = "Importing market data…"
        elif state.error:
            text = "Import failed · Open dashboard"
        else:
            from datetime import datetime
            check = datetime.fromtimestamp(state.next_check / 1000).strftime("%H:%M")
            text = "Next check " + check if state.next_check else "Starting…"
        self.info.setTitle_(text)
        self.syncFiles()

    @objc.python_method
    def showPort(self):
        state = "" if self.dashboard.url else " · Unavailable"
        self.port_entry.setTitle_(f"Dashboard Port… ({self.dashboard.port}{state})")

    @objc.python_method
    def portDialog(self, value, note):
        box = kit.NSAlert.alloc().init()
        box.setMessageText_("Dashboard Port")
        box.setInformativeText_(note + f"Local access only (127.0.0.1). Default port is {DEFAULT_PORT}.")
        field = kit.NSTextField.alloc().initWithFrame_(((0, 0), (260, 24)))
        field.setStringValue_(str(value))
        box.setAccessoryView_(field)
        box.addButtonWithTitle_("Apply")
        box.addButtonWithTitle_("Cancel")
        box.addButtonWithTitle_("Use Default")
        box.window().setInitialFirstResponder_(field)
        return box, field

    def dashboardPort_(self, sender):
        value = self.dashboard.port
        note = "" if self.dashboard.url else (
            f"Port {value} is unavailable. Retry or choose another port. Background imports continue. ")
        kit.NSApplication.sharedApplication().activateIgnoringOtherApps_(True)
        while True:
            box, field = self.portDialog(value, note)
            choice = box.runModal()
            if choice == kit.NSAlertThirdButtonReturn:
                value = DEFAULT_PORT
            elif choice == kit.NSAlertFirstButtonReturn:
                value = field.stringValue()
            else:
                return
            try:
                port = parse_port(value)
                self.dashboard.change_port(port)
            except ValueError as exc:
                note = str(exc) + " "
                continue
            except OSError:
                note = f"Port {port} is unavailable. Choose another port or retry. "
                continue
            self.preferences.setInteger_forKey_(port, PORT_KEY)
            self.showPort()
            self.open_(None)
            return

    def open_(self, sender):
        if not self.dashboard.url:
            self.dashboardPort_(sender)
            return
        kit.NSWorkspace.sharedWorkspace().openURL_(Foundation.NSURL.URLWithString_(self.dashboard.url))

    def copyReport_(self, sender):
        try:
            report = self.dashboard.copy_report()
            board = kit.NSPasteboard.generalPasteboard()
            board.clearContents()
            if not board.setString_forType_(report, kit.NSPasteboardTypeString):
                raise RuntimeError("Pasteboard unavailable")
            self.item.button().setTitle_("GQ ✓")
            self.copy_timer = Foundation.NSTimer.scheduledTimerWithTimeInterval_target_selector_userInfo_repeats_(
                2.0, self, "resetTitle:", None, False)
        except Exception:
            logging.exception("Copy Report failed")
            self.alert("Could not copy report", "Open the dashboard and try Copy Report again.")

    def resetTitle_(self, sender):
        self.item.button().setTitle_("GQ "+self.badge+(" ↑" if self.available else ""))

    def login_(self, sender):
        service = sm.SMAppService.mainAppService()
        if service.status() == sm.SMAppServiceStatusEnabled:
            ok, error = service.unregisterAndReturnError_(None)
        elif service.status() == sm.SMAppServiceStatusRequiresApproval:
            sm.SMAppService.openSystemSettingsLoginItems()
            return
        else:
            ok, error = service.registerAndReturnError_(None)
        self.refresh_(None)
        if not ok or service.status() == sm.SMAppServiceStatusRequiresApproval:
            warning = kit.NSAlert.alloc().init()
            warning.setMessageText_("Check Login Items in System Settings")
            warning.setInformativeText_(str(error) if error else "Allow GoblinQuant to start at login.")
            warning.runModal()
            sm.SMAppService.openSystemSettingsLoginItems()

    @objc.python_method
    def alert(self, title, detail, action=None):
        box = kit.NSAlert.alloc().init()
        box.setMessageText_(title)
        box.setInformativeText_(detail)
        box.addButtonWithTitle_(action or "OK")
        if action:
            box.addButtonWithTitle_("Later")
        kit.NSApplication.sharedApplication().activateIgnoringOtherApps_(True)
        return box.runModal() == kit.NSAlertFirstButtonReturn

    @objc.python_method
    def worker(self, kind, fn):
        self.updating = True
        self.update_entry.setEnabled_(False)
        self.update_entry.setTitle_("Downloading and testing…" if kind == "install" else "Checking…")

        def background():
            try:
                self.results.put((kind, fn(), None))
            except Exception as exc:
                logging.exception("Update failed")
                self.results.put((kind, None, exc))

        threading.Thread(target=background, daemon=True).start()

    def update_(self, sender):
        if self.updating:
            return
        if self.available:
            self.offer()
        else:
            self.worker("manual", lambda: updater.check(g.VERSION))

    @objc.python_method
    def offer(self):
        release = self.available
        if self.alert(f"Install GoblinQuant {release.version}?",
                      f"Current version: {g.VERSION}. Download from GitHub, verify, back up your "
                      "local database and restart GoblinQuant. Your portfolios will be kept.",
                      "Install & Restart"):
            self.worker("install", lambda: updater.prepare(release, updater.install_location(sys.executable)))

    def checkResults_(self, sender):
        if not self.badge_results.empty():
            self.badge, label = self.badge_results.get_nowait()
            self.item.button().setToolTip_(label)
            self.resetTitle_(None)
        if not self.sync_results.empty():
            local, remote = self.sync_results.get_nowait()
            self.sync_busy = False
            self.wow_entry.setEnabled_(True)
            self.github_entry.setEnabled_(True)
            self.wow_entry.setTitle_("Connect WoW Forever… · "+local)
            self.github_entry.setTitle_("GitHub Sync… · "+remote)
        if self.prompting:
            return
        if not self.updating and time.time() >= self.next_update:
            self.next_update = time.time() + 86400
            self.worker("automatic", lambda: updater.check(g.VERSION))
        try:
            kind, value, error = self.results.get_nowait()
        except queue.Empty:
            return
        self.prompting = True
        self.updating = False
        try:
            if error:
                if kind != "automatic":
                    self.alert("Update failed", message(error))
                return
            if kind == "install":
                try:
                    updater.launch(value, updater.install_location(sys.executable), g.DATABASE)
                except Exception as exc:
                    logging.exception("Failed to prepare restart")
                    shutil.rmtree(value, ignore_errors=True)
                    self.alert("Update failed", message(exc))
                    return
                self.quit_(None)
                return
            self.available = value
            if kind == "manual":
                if value:
                    self.offer()
                else:
                    self.alert("You're up to date", f"GoblinQuant {g.VERSION} is the latest release.")
        finally:
            self.prompting = False
            if not self.updating:
                self.update_entry.setEnabled_(True)
                self.update_entry.setTitle_(f"Install v{self.available.version}…" if self.available
                                            else "Check for Updates…")
                self.item.button().setTitle_("GQ "+self.badge+(" ↑" if self.available else ""))

    def quit_(self, sender):
        self.timer.invalidate()
        self.awake.refresh(False)
        self.dashboard.close()
        kit.NSApplication.sharedApplication().terminate_(None)


def main():
    os.environ.setdefault("SSL_CERT_FILE", certifi.where())
    smoke = "--smoke-test" in sys.argv
    app = kit.NSApplication.sharedApplication()
    app.setActivationPolicy_(kit.NSApplicationActivationPolicyAccessory)
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp)/"smoke.sqlite" if smoke else g.DATABASE
        path.parent.mkdir(parents=True, exist_ok=True)
        logging.basicConfig(filename=path.with_suffix(".log"), level=logging.WARNING)
        port = 0 if smoke else saved_port(Foundation.NSUserDefaults.standardUserDefaults().integerForKey_(PORT_KEY))
        dashboard = Dashboard(path, port=port)
        dashboard.start(background=not smoke)
        delegate = GoblinQuantMenu.alloc().init()
        delegate.install_(dashboard)
        if smoke:
            if (Path(sys.executable).parent / "GoblinQuantKeychain").exists():
                credentials._call("check")
            box, field = delegate.portDialog(DEFAULT_PORT, "")
            if parse_port(field.stringValue()) != DEFAULT_PORT or str(dashboard.port) not in delegate.port_entry.title():
                raise RuntimeError("Missing dashboard port controls")
            if delegate.awake_entry.title() != "Keep Mac Awake · Off":
                raise RuntimeError("Missing power menu")
            # Exercise the native APIs without modifying the user's preference.
            if delegate.awake.refresh(True) not in ("Active", "Waiting for AC power"):
                raise RuntimeError("Idle sleep assertion failed")
            if delegate.awake.refresh(False) != "Off":
                raise RuntimeError("Idle sleep release failed")
            for route in ("/", "/style.css", "/app.js", "/lab.js", "/lab/items", "/GoblinQuant.zip", "/api/conservative", "/report"):
                with urlopen(dashboard.url + route, timeout=10) as response:
                    if not response.read():
                        raise RuntimeError(route)
            dashboard.close()
            Path(sys.argv[sys.argv.index("--smoke-test")+1]).write_text("ok")
            return
        updater.ready(sys.argv, path.parent)
        failed = path.parent/"update-failed"
        if failed.exists():
            failed.unlink()
            delegate.alert("Previous version restored", "The update could not start. See update.log for details.")
        delegate.open_(None)
        try:
            app.run()
        finally:
            delegate.awake.refresh(False)


if __name__ == "__main__":
    main()
