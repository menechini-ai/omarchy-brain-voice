import QtQuick
import Quickshell
import Quickshell.Io
import Quickshell.Wayland
import qs.Commons

// Voice dock: a pill at the bottom of the screen while voice control is awake.
//
//   [ brain ]  [ ^  |||||| ]  [ stop ]
//
// The brain is the mark. The middle capsule shows the live voice level (yours
// and hers, same audio the daemon sends and plays) and its arrow hides or shows
// the conversation card that sits right above the dock. The brain opens the
// mode menu (Normal, Interview, Meet, Training). The square ends the
// conversation: in Interview/Meet it asks twice and writes the summary.
//
// Files written by the daemon (all under $XDG_RUNTIME_DIR/omarchy-brain-voice):
//   state.json   status
//   level        "<you> <oma>", about sixteen a second while awake
//   sessao.json  open session mode (reuniao / entrevista / treino)
// Shared with the conversation card (voice.transcript), written here and there:
//   panel-ui.json  {hidden, menu}: the card is hidden / the mode menu is open (the card rises above it)
// Colours come only from the live Omarchy palette.
Item {
  id: root

  property string status: "stopped"
  property real youLevel: 0
  property real omaLevel: 0
  property real updatedAt: 0
  property string sessaoModo: ""
  property string chosenMode: "off"
  property bool menuOpen: false
  property bool panelHidden: false
  property bool confirmEnd: false
  property real nowSeconds: Date.now() / 1000

  readonly property string dir: Quickshell.env("XDG_RUNTIME_DIR") + "/omarchy-brain-voice/"
  readonly property bool fresh: updatedAt > 0 && (nowSeconds - updatedAt) < 900
  readonly property bool active: status === "listening" || status === "thinking"
                              || status === "acting" || status === "confirm"
                              || status === "error"
  readonly property bool awake: active && fresh
  readonly property bool silentSession: sessaoModo === "reuniao" || sessaoModo === "entrevista"
  readonly property color tint: (status === "confirm" || status === "error") ? Color.urgent : Color.accent
  readonly property real level: Math.max(status === "listening" ? youLevel : 0, omaLevel)

  readonly property var modes: [
    { value: "off", label: "Normal" }, { value: "interview", label: "Interview" },
    { value: "meet", label: "Meet" }, { value: "training", label: "Training" }
  ]
  readonly property string modeLabel: {
    if (sessaoModo === "reuniao") return "Meet"
    if (sessaoModo === "entrevista") return "Interview"
    if (sessaoModo === "treino") return "Training"
    return "Normal"
  }

  // Rolling bars: the newest sample goes in the middle and spreads out, so the
  // capsule reads like a waveform that follows the voice.
  readonly property int barCount: 7
  property var bars: [0, 0, 0, 0, 0, 0, 0]
  function pushSample() {
    const next = bars.slice(1)
    next.push(level)
    bars = next
  }

  function run(args) { runner.exec(args) }
  // Tell the conversation card whether it is hidden and whether the mode menu is open above the dock.
  function publishUi() {
    run(["sh", "-c", 'printf "%s" "$2" > "$1/.panel-ui.tmp" && mv "$1/.panel-ui.tmp" "$1/panel-ui.json"',
         "sh", dir, JSON.stringify({ hidden: panelHidden, menu: menuOpen })])
  }
  onMenuOpenChanged: publishUi()

  // ---- moving the group: dock and card share one offset (saved in dock-pos), the card stays right above the dock ----
  // offX: pixels right of the screen centre; offY: pixels up from the default bottom margin.
  property real offX: 0
  property real offY: 0
  readonly property string stateDir: (Quickshell.env("XDG_STATE_HOME") || (Quickshell.env("HOME") + "/.local/state")) + "/omarchy-brain-voice"
  // Bounds for the widest card (900 px) and its height, so the dock and the card clamp the same way.
  function clampOff(x, y) {
    const sw = panel.screen ? panel.screen.width : 1920
    const sh = panel.screen ? panel.screen.height : 1080
    const maxX = Math.max(0, (sw - 900) / 2)
    const maxY = Math.max(0, sh - 700)
    return [Math.max(-maxX, Math.min(maxX, Math.round(x))), Math.max(0, Math.min(maxY, Math.round(y)))]
  }
  function savePos() {
    runner.exec(["sh", "-c", 'mkdir -p "$3" && printf "%s %s\\n" "$1" "$2" > "$3/.dock-pos.tmp" && mv "$3/.dock-pos.tmp" "$3/dock-pos"',
                 "sh", String(offX), String(offY), stateDir])
  }
  function resetPos() { offX = 0; offY = 0; savePos() }
  FileView {
    path: root.stateDir + "/dock-pos"
    watchChanges: true
    onFileChanged: reload()
    onLoaded: {
      const m = text().trim().match(/^(-?\d+) (-?\d+)$/)
      if (!m) return
      const c = root.clampOff(Number(m[1]), Number(m[2]))
      root.offX = c[0]
      root.offY = c[1]
    }
  }
  // With a session open, changing the mode ends it first (the summary is saved), then listens again.
  readonly property bool modeLocked: sessaoModo !== ""
  readonly property var modeOfSession: ({ "reuniao": "meet", "entrevista": "interview", "treino": "training" })
  function chooseMode(value) {
    menuOpen = false
    if (modeLocked && modeOfSession[sessaoModo] === value) return  // already in this mode
    chosenMode = value
    // `listen end` writes the summary and goes idle; wait for that (up to 90 s) before restarting.
    const wait = modeLocked
      ? "omarchy-brain-voice listen end; for i in $(seq 90); do omarchy-brain-voice status --json | grep -q '\"status\": \"idle\"' && break; sleep 1; done; "
      : ""
    // The mode is read when listening starts: set it, restart the voice and listen again.
    run(["sh", "-c", wait + "omarchy-brain-voice settings set session_mode " + value
         + " && omarchy-brain-voice settings restart; sleep 3; omarchy-brain-voice listen start"])
  }
  function stopClicked() {
    if (silentSession) {
      if (confirmEnd) { confirmEnd = false; confirmTimer.stop(); run(["omarchy-brain-voice", "listen", "end"]) }
      else { confirmEnd = true; confirmTimer.restart() }
    } else {
      run(["omarchy-brain-voice", "listen", "stop"])
    }
  }

  FileView {
    path: root.dir + "state.json"
    watchChanges: true
    onFileChanged: reload()
    onLoaded: {
      try {
        const p = JSON.parse(text())
        root.status = p.status || "idle"
        root.updatedAt = Number(p.updated) || 0
      } catch (e) { root.status = "error"; root.updatedAt = 0 }
    }
    onLoadFailed: { root.status = "stopped"; root.updatedAt = 0 }
  }

  // Polled, not watched: the file is replaced many times a second.
  FileView {
    id: levelFile
    path: root.dir + "level"
    onLoaded: {
      const parts = text().split(" ")
      const you = parseFloat(parts[0])
      const oma = parseFloat(parts[1])
      root.youLevel = isFinite(you) ? Math.max(0, Math.min(1, you)) : 0
      root.omaLevel = isFinite(oma) ? Math.max(0, Math.min(1, oma)) : 0
    }
    onLoadFailed: { root.youLevel = 0; root.omaLevel = 0 }
  }

  FileView {
    path: root.dir + "sessao.json"
    watchChanges: true
    onFileChanged: reload()
    onLoaded: {
      try { root.sessaoModo = JSON.parse(text()).modo || "" } catch (e) { root.sessaoModo = "" }
    }
    onLoadFailed: root.sessaoModo = ""
  }

  FileView {
    path: root.dir + "panel-ui.json"
    watchChanges: true
    onFileChanged: reload()
    onLoaded: {
      try {
        const p = JSON.parse(text())
        root.panelHidden = p.hidden === true
        if (p.menu === true && !root.menuOpen) root.publishUi()  // a menu flag left over from before a restart
      } catch (e) { root.panelHidden = false }
    }
    onLoadFailed: root.panelHidden = false
  }

  Process { id: runner }

  Timer { running: true; interval: 30000; repeat: true; onTriggered: root.nowSeconds = Date.now() / 1000 }
  Timer {
    running: root.awake
    interval: 80
    repeat: true
    onTriggered: { levelFile.reload(); root.pushSample() }
    onRunningChanged: if (!running) { root.youLevel = 0; root.omaLevel = 0; root.bars = [0, 0, 0, 0, 0, 0, 0]; root.menuOpen = false }
  }
  Timer { id: confirmTimer; interval: 3000; onTriggered: root.confirmEnd = false }

  PanelWindow {
    id: panel
    visible: root.awake
    anchors { bottom: true; left: true }
    margins {
      bottom: 36 + root.offY
      left: Math.round(((panel.screen ? panel.screen.width : 1920) - panel.implicitWidth) / 2 + root.offX)
    }
    implicitWidth: 380
    implicitHeight: 76 + (root.menuOpen ? 220 : 0)
    color: "transparent"
    WlrLayershell.namespace: "omarchy-brain-voice-orb"
    WlrLayershell.layer: WlrLayer.Overlay
    WlrLayershell.keyboardFocus: WlrKeyboardFocus.None
    exclusionMode: ExclusionMode.Ignore
    // The pointer is taken only where the dock and the menu are drawn.
    mask: Region { regions: [ Region { item: dock }, Region { item: menu } ] }

    // ---- mode menu (opens above the dock) ----
    Rectangle {
      id: menu
      visible: root.menuOpen
      anchors.horizontalCenter: parent.horizontalCenter
      anchors.bottom: dock.top
      anchors.bottomMargin: 8
      width: 190
      height: root.menuOpen ? modeCol.implicitHeight + 16 + (root.modeLocked ? 26 : 0) : 0
      radius: 18
      color: Qt.rgba(Color.background.r, Color.background.g, Color.background.b, 0.96)
      border.width: 1
      border.color: Qt.rgba(Color.accent.r, Color.accent.g, Color.accent.b, 0.35)
      Text {
        visible: root.modeLocked
        anchors.horizontalCenter: parent.horizontalCenter
        y: parent.height - 24
        text: "Trocar encerra a sessão"
        color: Color.muted
        font.pixelSize: 11
      }
      Column {
        id: modeCol
        x: 9; y: 8
        spacing: 4
        Repeater {
          model: root.modes
          delegate: Rectangle {
            required property var modelData
            readonly property bool current: modelData.label === root.modeLabel
            width: 172; height: 34; radius: 12
            opacity: 1
            color: current ? Qt.rgba(root.tint.r, root.tint.g, root.tint.b, 0.28)
                           : (hov.containsMouse ? Qt.rgba(Color.foreground.r, Color.foreground.g, Color.foreground.b, 0.10) : "transparent")
            Text { anchors.verticalCenter: parent.verticalCenter; x: 14; text: parent.modelData.label; color: Color.foreground; font.pixelSize: 13 }
            Text { visible: parent.current; anchors.verticalCenter: parent.verticalCenter; anchors.right: parent.right; anchors.rightMargin: 14; text: "\u2022"; color: root.tint; font.pixelSize: 16 }
            MouseArea { id: hov; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: root.chooseMode(parent.modelData.value) }
          }
        }
      }
    }

    // ---- dock ----
    Rectangle {
      id: dock
      anchors.horizontalCenter: parent.horizontalCenter
      anchors.bottom: parent.bottom
      height: 64
      width: dockRow.implicitWidth + 20
      radius: 32
      color: Qt.rgba(Color.background.r, Color.background.g, Color.background.b, 0.95)
      border.width: 1
      border.color: Qt.rgba(root.tint.r, root.tint.g, root.tint.b, 0.4)
      opacity: root.awake ? 1 : 0
      Behavior on opacity { NumberAnimation { duration: 220 } }

      MouseArea {  // drag the group by this dock's background; double click puts it back
        id: dragArea
        anchors.fill: parent
        acceptedButtons: Qt.LeftButton
        cursorShape: pressed ? Qt.ClosedHandCursor : Qt.OpenHandCursor
        property real px: 0
        property real py: 0
        onPressed: (m) => { px = m.x; py = m.y }
        onPositionChanged: (m) => {
          if (!pressed) return
          const c = root.clampOff(root.offX + (m.x - px), root.offY - (m.y - py))
          root.offX = c[0]
          root.offY = c[1]
        }
        onReleased: root.savePos()
        onDoubleClicked: root.resetPos()
      }

      Row {
        id: dockRow
        anchors.centerIn: parent
        spacing: 10

        Rectangle {  // brain mark; opens the mode menu
          width: 44; height: 44; radius: 22
          anchors.verticalCenter: parent.verticalCenter
          color: Qt.rgba(Color.foreground.r, Color.foreground.g, Color.foreground.b, 0.07)
          Text {
            anchors.centerIn: parent
            text: "\uDB82\uDDD1"  // nf-md-brain
            color: root.tint
            font.pixelSize: 24
          }
          MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: root.menuOpen = !root.menuOpen }
        }

        Rectangle {  // arrow (hide / show the conversation card) + live bars
          width: 150; height: 44; radius: 22
          anchors.verticalCenter: parent.verticalCenter
          color: Qt.rgba(Color.foreground.r, Color.foreground.g, Color.foreground.b, 0.07)

          Item {  // arrow, a click target of its own
            id: arrowBox
            x: 4; width: 50; height: parent.height
            Text {
              anchors.centerIn: parent
              text: root.panelHidden ? "\u2303" : "\u2304"
              color: root.tint
              font.pixelSize: 20
              font.bold: true
            }
            MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: { root.panelHidden = !root.panelHidden; root.publishUi() } }
          }

          Row {
            anchors.verticalCenter: parent.verticalCenter
            x: 62
            spacing: 5
            Repeater {
              model: root.barCount
              Rectangle {
                required property int index
                // Middle bars are the tallest; the voice level scales them all.
                readonly property real shape: 1 - Math.abs(index - 3) * 0.17
                width: 5; radius: 2.5
                height: 8 + 26 * Math.min(1, root.bars[index] * 1.6) * shape
                anchors.verticalCenter: parent.verticalCenter
                color: root.tint
                opacity: 0.55 + 0.45 * Math.min(1, root.bars[index] * 2)
                Behavior on height { NumberAnimation { duration: 80 } }
              }
            }
          }

        }

        Rectangle {  // stop / end
          width: root.confirmEnd ? endText.implicitWidth + 24 : 44; height: 44; radius: 22
          anchors.verticalCenter: parent.verticalCenter
          color: root.confirmEnd ? Qt.rgba(Color.urgent.r, Color.urgent.g, Color.urgent.b, 0.45)
                                 : Qt.rgba(Color.foreground.r, Color.foreground.g, Color.foreground.b, 0.07)
          Rectangle { visible: !root.confirmEnd; anchors.centerIn: parent; width: 18; height: 18; radius: 4; color: root.tint }
          Text { id: endText; visible: root.confirmEnd; anchors.centerIn: parent; text: "Encerrar?"; color: Color.foreground; font.pixelSize: 12 }
          MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: root.stopClicked() }
        }
      }
    }
  }
}
