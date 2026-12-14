"""macOS menu bar entry point. The UI runs in the default browser."""

import logging
import os
import sys
import tempfile
from pathlib import Path
from urllib.request import urlopen

import AppKit as kit
import Foundation
import ServiceManagement as sm
import certifi

import goblinquant as g
from dashboard import Dashboard


class GoblinQuantMenu(Foundation.NSObject):
    def install_(self, dashboard):
        self.dashboard = dashboard
        self.item = kit.NSStatusBar.systemStatusBar().statusItemWithLength_(kit.NSVariableStatusItemLength)
        self.item.button().setTitle_("GQ")
        menu = kit.NSMenu.alloc().init()
        for title, action in [("GoblinQuant", None), ("Open Dashboard", "open:"),
                              ("Start at Login", "login:"), ("Quit GoblinQuant", "quit:")]:
            entry = menu.addItemWithTitle_action_keyEquivalent_(title, action, "")
            if action:
                entry.setTarget_(self)
            if action == "login:":
                self.login_entry = entry
            elif not action:
                self.info = entry
        self.item.setMenu_(menu)
        self.refresh_(None)
        self.timer = Foundation.NSTimer.scheduledTimerWithTimeInterval_target_selector_userInfo_repeats_(
            10.0, self, "refresh:", None, True)

    def refresh_(self, sender):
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

    def open_(self, sender):
        kit.NSWorkspace.sharedWorkspace().openURL_(Foundation.NSURL.URLWithString_(self.dashboard.url))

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

    def quit_(self, sender):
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
        dashboard = Dashboard(path)
        dashboard.start(background=not smoke)
        delegate = GoblinQuantMenu.alloc().init()
        delegate.install_(dashboard)
        if smoke:
            for route in ("/", "/style.css", "/app.js", "/api/conservative"):
                with urlopen(dashboard.url + route, timeout=10) as response:
                    if not response.read():
                        raise RuntimeError(route)
            dashboard.close()
            Path(sys.argv[sys.argv.index("--smoke-test")+1]).write_text("ok")
            return
        delegate.open_(None)
        app.run()


if __name__ == "__main__":
    main()
