import QtQuick
import Quickshell
import Quickshell.Io
import qs.Ui

// Reads the state file the daemon writes on every transition, so the bar
// reflects what the assistant is doing without polling a process.
BarWidget {
  id: root
  moduleName: "voice.indicator"

  property string status: "stopped"
  property string label: ""

  // Only in use: the icon leaves the bar while the assistant is idle or the daemon is stopped.
  // Super+Shift+V still turns it on (the daemon keeps running; the microphone stays closed).
  readonly property bool inUse: status !== "idle" && status !== "stopped"
  visible: inUse

  readonly property var icons: ({
    "stopped":   "󰍭",
    "idle":      "󰍬",
    "listening": "󰍬",
    "thinking":  "󱚟",
    "acting":    "󱐋",
    "confirm":   "󰀦",
    "error":     "󰍭",
    // No API key yet. A fresh install lands here rather than looking broken.
    "unconfigured": "󰍭"
  })

  FileView {
    id: state
    path: Quickshell.env("XDG_RUNTIME_DIR") + "/omarchy-brain-voice/state.json"
    watchChanges: true
    onFileChanged: reload()
    onLoaded: {
      try {
        const parsed = JSON.parse(state.text())
        root.status = parsed.status || "idle"
        root.label = parsed.text || ""
      } catch (e) {
        root.status = "error"
        root.label = ""
      }
    }
    onLoadFailed: {
      root.status = "stopped"
      root.label = ""
    }
  }

  implicitWidth: inUse ? button.implicitWidth : 0
  implicitHeight: inUse ? button.implicitHeight : 0

  BarIconButton {
    id: button
    anchors.fill: parent
    bar: root.bar
    text: root.icons[root.status] || root.icons["idle"]
    active: root.status === "listening" || root.status === "thinking"
             || root.status === "acting" || root.status === "confirm"
    tooltipText: root.label !== ""
                 ? root.status + " — " + root.label
                 : "Voice control: " + root.status
    onPressed: function(b) {
      if (root.status === "confirm")
        root.bar.run("omarchy-brain-voice listen confirm")
      else
        root.bar.run("omarchy-brain-voice listen toggle")
    }
  }
}
