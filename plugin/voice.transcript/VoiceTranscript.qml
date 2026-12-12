import QtQuick
import Quickshell
import Quickshell.Io
import Quickshell.Wayland
import qs.Commons

// Conversation card.
//
// Interview / Meet ("compact" layout): a pill on top (Esconder, Encerrar) and two
// panels side by side: what was heard (left) and the latest answer (right),
// quick-action chips (Responder, Esclarecer, Recap, Pergunta de retorno) and a
// typed question field. The AI answers only when asked; nothing is spoken.
// Normal / Training: the plain bubble list with a status strip.
//
// Runtime files written by the daemon:
//   state.json         status
//   conversation.json  last turns, already secret-masked
//   sessao.json        {modo, tema, aviso_ate}; the orb also reads it to hide itself
Item {
  id: root

  property string status: "stopped"
  property real updatedAt: 0
  property var turns: []
  property real avisoAte: 0
  property real tick: Date.now() / 1000
  readonly property bool avisando: avisoAte > tick
  property string sessaoModo: ""
  property string modelLabel: ""
  property bool hidden: false
  property real nowSeconds: Date.now() / 1000

  // Two-panel layout (Interview / Meet): heard lines on the left, the latest answer on the right.
  readonly property var heardTurns: turns.filter(t => t.role === "user")
  readonly property string latestAnswer: {
    for (let i = turns.length - 1; i >= 0; i--) if (turns[i].role !== "user") return String(turns[i].text)
    return ""
  }
  // Safe rich text for the answer: escape everything first, then allow only bold, bullets and line breaks.
  function answerHtml(text) {
    const esc = String(text).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")
    return esc.split("\n").map(l => l.replace(/^\s*[-*]\s+/, "\u2022 ")).join("<br>")
              .replace(/\*\*([^*]+)\*\*/g, "<b>$1</b>")
  }
  readonly property bool compact: sessaoModo === "reuniao" || sessaoModo === "entrevista"
  readonly property bool normal: sessaoModo === ""   // sem sessão nem treino: tem o botão de lixeira (limpar) e o campo de digitar
  readonly property string dir: Quickshell.env("XDG_RUNTIME_DIR") + "/omarchy-brain-voice/"
  readonly property bool fresh: updatedAt > 0 && (nowSeconds - updatedAt) < 900
  readonly property bool active: status === "listening" || status === "thinking"
                              || status === "acting" || status === "confirm"
                              || status === "error"
  readonly property bool awake: active && (compact ? fresh : (!hidden && (normal || (fresh && turns.length > 0))))
  readonly property string statusText: status === "listening" ? "Ouvindo..."
                                    : status === "thinking" ? "Pensando..."
                                    : status === "acting" ? "Executando..."
                                    : status === "confirm" ? "Aguardando: confirma ou cancela"
                                    : status === "error" ? "Erro" : ""
  readonly property string modeText: sessaoModo === "reuniao" ? "Reunião: só anotando"
                                  : sessaoModo === "entrevista" ? "Entrevista: só anotando"
                                  : sessaoModo === "treino" ? "Treino: " + statusText
                                  : statusText

  function run(args) { runner.exec(args) }

  // ---- attached to the dock: the card sits right above it, centred; the dock's arrow hides/shows it ----
  // Shared with the dock (voice.orb) through panel-ui.json: {hidden, menu}. `menu` is the dock's mode menu
  // being open, which opens upward and so pushes the card up with it.
  property bool menuOpen: false
  readonly property int dockClearance: 108   // dock bottom margin (36) + dock height (64) + gap (8)
  readonly property int menuClearance: 340   // the same with the mode menu open above the dock
  FileView {
    path: root.dir + "panel-ui.json"
    watchChanges: true
    onFileChanged: reload()
    onLoaded: {
      try {
        const p = JSON.parse(text())
        root.hidden = p.hidden === true
        root.menuOpen = p.menu === true
      } catch (e) { root.hidden = false; root.menuOpen = false }
    }
    onLoadFailed: { root.hidden = false; root.menuOpen = false }
  }
  // ---- moving the group: dock and card share one offset (saved in dock-pos), the card stays right above the dock ----
  // offX: pixels right of the screen centre; offY: pixels up from the default bottom margin.
  property real offX: 0
  property real offY: 0
  readonly property string stateDir: (Quickshell.env("XDG_STATE_HOME") || (Quickshell.env("HOME") + "/.local/state")) + "/omarchy-brain-voice"
  // Bounds for the widest card (900 px) and its height, so the dock and the card clamp the same way.
  function clampOff(x, y) {
    const sw = win.screen ? win.screen.width : 1920
    const sh = win.screen ? win.screen.height : 1080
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
  function setHidden(value) {
    hidden = value
    runner.exec(["sh", "-c", 'printf "%s" "$2" > "$1/.panel-ui.tmp" && mv "$1/.panel-ui.tmp" "$1/panel-ui.json"',
                 "sh", dir, JSON.stringify({ hidden: value, menu: menuOpen })])
  }
  function chat(text) {
    const t = (text || "").trim()
    if (t !== "") run(["omarchy-brain-voice", "listen", "say", t])
  }
  function ask(text) {
    const t = (text || "").trim()
    if (t !== "") run(["omarchy-brain-voice", "listen", "ask", t])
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
      } catch (e) { root.status = "idle" }
    }
    onLoadFailed: root.status = "stopped"
  }

  FileView {
    path: root.dir + "conversation.json"
    watchChanges: true
    onFileChanged: reload()
    onLoaded: {
      try { root.turns = (JSON.parse(text()).turns || []).slice(-40) }
      catch (e) { root.turns = [] }
    }
    onLoadFailed: root.turns = []
  }

  FileView {
    path: root.dir + "sessao.json"
    watchChanges: true
    onFileChanged: reload()
    onLoaded: {
      try {
        const p = JSON.parse(text())
        root.sessaoModo = p.modo || ""
        root.avisoAte = Number(p.aviso_ate) || 0
      } catch (e) { root.sessaoModo = ""; root.avisoAte = 0 }
    }
    onLoadFailed: { root.sessaoModo = ""; root.avisoAte = 0 }
  }

  // Which model answers (read-only here; changed in the settings card).
  Process {
    id: modelReader
    command: ["omarchy-brain-voice", "settings", "get"]
    running: true
    stdout: StdioCollector {
      onStreamFinished: {
        try {
          const items = JSON.parse(text).items
          for (const i of items) if (i.key === "model") root.modelLabel = String(i.value).replace("claude-", "").replace("-5-5", " 5.5")
        } catch (e) {}
      }
    }
  }

  Process { id: runner }

  Timer { running: true; interval: 30000; repeat: true; onTriggered: root.nowSeconds = Date.now() / 1000 }
  // One-second tick only while the "ending soon" warning is up.
  Timer { running: root.avisoAte > 0; interval: 1000; repeat: true; onTriggered: root.tick = Date.now() / 1000 }

  PanelWindow {
    id: win
    readonly property int pillH: root.compact ? 40 : 0
    readonly property int cardH: root.compact ? 450 : 420
    visible: root.awake
    anchors { bottom: true }
    anchors.left: true
    margins {
      bottom: (root.menuOpen ? root.menuClearance : root.dockClearance) + root.offY
      left: Math.round(((win.screen ? win.screen.width : 1920) - win.implicitWidth) / 2 + root.offX)
    }
    implicitWidth: root.compact ? 900 : 440
    implicitHeight: pillH + (root.hidden && root.compact ? 0 : cardH + (root.compact ? 8 : 0))
    color: "transparent"
    WlrLayershell.namespace: "omarchy-brain-voice-transcript"
    WlrLayershell.layer: WlrLayer.Overlay
    WlrLayershell.keyboardFocus: (root.compact || root.normal) ? WlrKeyboardFocus.OnDemand : WlrKeyboardFocus.None
    exclusionMode: ExclusionMode.Ignore
    // The pointer is taken only where the pill and the card are drawn.
    mask: Region {
      regions: [ Region { item: pill }, Region { item: card } ]
    }

    // ---- pill: Esconder | Continuar (inactivity warning); Encerrar lives in the dock ----
    Rectangle {
      id: pill
      visible: root.compact
      anchors.horizontalCenter: parent.horizontalCenter
      y: 0
      height: root.compact ? 34 : 0
      width: pillRow.implicitWidth + 24
      radius: 17
      color: Qt.rgba(Color.background.r, Color.background.g, Color.background.b, 0.85)
      border.width: 1
      border.color: Qt.rgba(Color.accent.r, Color.accent.g, Color.accent.b, 0.35)

      Row {
        id: pillRow
        anchors.centerIn: parent
        spacing: 8

        Rectangle {  // Esconder / Mostrar
          width: hideText.implicitWidth + 22; height: 24; radius: 12
          anchors.verticalCenter: parent.verticalCenter
          color: Qt.rgba(Color.foreground.r, Color.foreground.g, Color.foreground.b, 0.08)
          Text { id: hideText; anchors.centerIn: parent; text: root.hidden ? "Mostrar" : "Esconder"; color: Color.foreground; font.pixelSize: 11 }
          MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: root.setHidden(!root.hidden) }
        }
        Rectangle {  // Continuar (only while the inactivity warning is up)
          visible: root.avisando
          width: visible ? keepText.implicitWidth + 22 : 0; height: 24; radius: 12
          anchors.verticalCenter: parent.verticalCenter
          color: Qt.rgba(Color.urgent.r, Color.urgent.g, Color.urgent.b, 0.3)
          border.width: 1; border.color: Color.urgent
          Text {
            id: keepText; anchors.centerIn: parent; color: Color.foreground; font.pixelSize: 11
            text: "Continuar " + Math.max(0, Math.ceil(root.avisoAte - root.tick)) + "s"
          }
          MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: root.run(["omarchy-brain-voice", "listen", "keep"]) }
        }
      }
    }

    // ---- card ----
    Rectangle {
      id: card
      visible: !(root.hidden && root.compact)
      anchors.bottom: parent.bottom
      width: parent.width
      height: (root.hidden && root.compact) ? 0 : win.cardH
      radius: 18
      color: Qt.rgba(Color.background.r, Color.background.g, Color.background.b, 0.95)
      border.width: 1
      border.color: Qt.rgba(Color.accent.r, Color.accent.g, Color.accent.b, 0.35)
      clip: true
      MouseArea { anchors.fill: parent }  // never let a click fall through the card

      // status strip
      Item {
        id: strip
        x: 16; y: 12
        width: card.width - 32
        height: 22
        Row {
          id: dots
          spacing: 4
          anchors.verticalCenter: parent.verticalCenter
          Repeater {
            model: 4
            Rectangle {
              width: 3; height: 8; radius: 2
              color: root.status === "error" || root.status === "confirm" ? Color.urgent : Color.accent
              opacity: root.status === "listening" ? 1 : 0.4
              SequentialAnimation on height {
                running: root.status === "listening" && root.awake
                loops: Animation.Infinite
                PauseAnimation { duration: index * 110 }
                NumberAnimation { to: 14; duration: 260; easing.type: Easing.InOutSine }
                NumberAnimation { to: 6; duration: 260; easing.type: Easing.InOutSine }
              }
            }
          }
        }
        Text {
          anchors.left: dots.right
          anchors.leftMargin: 10
          anchors.verticalCenter: parent.verticalCenter
          text: root.modeText
          color: Color.muted
          font.pixelSize: 11
        }
        MouseArea {  // drag the group by this strip; double click puts it back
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
      }

      // conversation
      ListView {
        id: list
        x: 16
        y: strip.y + strip.height + (root.compact ? 30 : 8)
        width: root.compact ? 300 : card.width - 32
        height: (root.compact ? card.height - 12 : (root.normal ? chatbar.y : footer.y) - 8) - y
        spacing: root.compact ? 8 : 8
        interactive: true
        boundsBehavior: Flickable.StopAtBounds
        flickableDirection: Flickable.VerticalFlick
        clip: true
        model: root.compact ? root.heardTurns : root.turns

        // Follow new text while at the bottom; stop following once you scroll back.
        property bool follow: true
        onMovementStarted: follow = false
        onMovementEnded: follow = atYEnd
        onAtYEndChanged: if (atYEnd) follow = true
        onCountChanged: if (follow) positionViewAtEnd()
        onContentHeightChanged: if (follow) positionViewAtEnd()

        Rectangle {  // thin scroll indicator, outside the scrolling content
          parent: card
          visible: list.contentHeight > list.height
          x: list.x + list.width + 8
          width: 3
          radius: 1.5
          height: Math.max(24, list.height * list.visibleArea.heightRatio)
          y: list.y + list.visibleArea.yPosition * list.height
          color: Qt.rgba(Color.foreground.r, Color.foreground.g, Color.foreground.b, 0.35)
        }

        delegate: Item {
          id: row
          required property var modelData
          required property int index
          readonly property bool mine: modelData.role === "user"
          readonly property bool newest: index === root.turns.length - 1
          property int shown: (!mine && newest) ? 0 : modelData.text.length
          width: list.width
          height: root.compact ? plain.implicitHeight : bubble.height

          // Typewriter for the newest answer, paced like speech.
          Timer {
            running: !row.mine && row.newest && row.shown < row.modelData.text.length
            interval: 28
            repeat: true
            onTriggered: row.shown = Math.min(row.modelData.text.length, row.shown + 2)
          }

          // compact: the heard question in italics, the answer in normal text, no bubbles
          Text {
            id: plain
            visible: root.compact
            width: parent.width
            text: row.modelData.text.substring(0, row.shown)
            wrapMode: Text.WordWrap
            font.pixelSize: root.compact ? 12 : (row.mine ? 12 : 14)
            font.italic: !root.compact && row.mine
            color: root.compact ? Color.foreground : (row.mine ? Color.muted : Color.foreground)
            opacity: root.compact ? 0.85 : 1
          }

          // plain layout: bubbles
          Rectangle {
            id: bubble
            visible: !root.compact
            anchors.right: row.mine ? parent.right : undefined
            anchors.left: row.mine ? undefined : parent.left
            width: Math.min(parent.width * 0.88, label.implicitWidth + 28)
            height: label.implicitHeight + 20
            radius: 14
            topRightRadius: row.mine ? 4 : 14
            topLeftRadius: row.mine ? 14 : 4
            color: row.mine ? Qt.rgba(Color.accent.r, Color.accent.g, Color.accent.b, 0.16)
                            : Qt.rgba(Color.foreground.r, Color.foreground.g, Color.foreground.b, 0.07)
            border.width: 1
            border.color: row.mine ? Qt.rgba(Color.accent.r, Color.accent.g, Color.accent.b, 0.3)
                                   : Qt.rgba(Color.foreground.r, Color.foreground.g, Color.foreground.b, 0.1)
            Text {
              id: label
              anchors.centerIn: parent
              width: Math.min(implicitWidth, bubble.parent.width * 0.88 - 28)
              text: row.modelData.text.substring(0, row.shown)
              wrapMode: Text.WordWrap
              color: Color.foreground
              font.pixelSize: 13
            }
          }
        }
      }

      // two-panel headers and divider (compact only)
      Text {
        visible: root.compact
        x: list.x; y: strip.y + strip.height + 8
        text: "Transcrição"
        color: Color.muted; font.pixelSize: 11; font.bold: true
      }
      Text {
        visible: root.compact
        x: answerPane.x; y: strip.y + strip.height + 8
        text: "Resposta"
        color: Color.accent; font.pixelSize: 11; font.bold: true
      }
      Rectangle {
        visible: root.compact
        x: list.x + list.width + 13
        y: list.y - 22
        width: 1
        height: card.height - y - 12
        color: Qt.rgba(Color.foreground.r, Color.foreground.g, Color.foreground.b, 0.12)
      }

      // the latest answer, big enough to read at a glance (compact only)
      Item {
        id: answerPane
        visible: root.compact
        x: list.x + list.width + 28
        y: list.y
        width: card.width - x - 16
        height: footer.y - y - 8
        Flickable {
          id: answerFlick
          anchors.fill: parent
          clip: true
          contentHeight: answerText.implicitHeight
          boundsBehavior: Flickable.StopAtBounds
          flickableDirection: Flickable.VerticalFlick
          Text {
            id: answerText
            width: answerFlick.width
            visible: root.latestAnswer.length > 0
            text: root.answerHtml(root.latestAnswer)
            textFormat: Text.StyledText
            wrapMode: Text.WordWrap
            font.pixelSize: 16
            lineHeight: 1.2
            color: Color.foreground
          }
          Text {
            width: answerFlick.width
            visible: root.latestAnswer.length === 0
            text: "Aperte Responder para uma resposta curta, fácil de falar."
            wrapMode: Text.WordWrap
            font.pixelSize: 13
            color: Color.muted
          }
        }
      }

      // normal mode: typed chat + trash button (the conversation and Claude's context start over)
      Item {
        id: chatbar
        visible: root.normal
        x: 16
        width: card.width - 32
        height: root.normal ? 36 : 0
        y: card.height - height - 12

        Rectangle {  // trash: clear
          id: clearBtn
          anchors.verticalCenter: parent.verticalCenter
          width: 30; height: 30; radius: 15
          color: clearArea.pressed ? Qt.rgba(Color.urgent.r, Color.urgent.g, Color.urgent.b, 0.3)
                                   : Qt.rgba(Color.foreground.r, Color.foreground.g, Color.foreground.b, 0.07)
          border.width: 1
          border.color: Qt.rgba(Color.foreground.r, Color.foreground.g, Color.foreground.b, 0.15)
          Text {  // trash can (Nerd Font glyph)
            anchors.centerIn: parent
            text: "\uf1f8"
            color: Color.foreground
            font.family: "JetBrainsMono Nerd Font"
            font.pixelSize: 14
          }
          MouseArea {
            id: clearArea
            anchors.fill: parent
            cursorShape: Qt.PointingHandCursor
            onClicked: root.run(["omarchy-brain-voice", "listen", "clear"])
          }
        }
        Rectangle {  // typed message
          id: chatField
          anchors.left: clearBtn.right; anchors.leftMargin: 8
          anchors.right: sendBtn.left; anchors.rightMargin: 8
          anchors.verticalCenter: parent.verticalCenter
          height: 34; radius: 10
          color: Qt.rgba(Color.foreground.r, Color.foreground.g, Color.foreground.b, 0.06)
          border.width: 1
          border.color: chatInput.activeFocus ? Color.accent : Qt.rgba(Color.foreground.r, Color.foreground.g, Color.foreground.b, 0.12)
          TextInput {
            id: chatInput
            anchors.fill: parent
            anchors.leftMargin: 10; anchors.rightMargin: 10
            verticalAlignment: TextInput.AlignVCenter
            color: Color.foreground
            font.pixelSize: 12
            clip: true
            selectByMouse: true
            onAccepted: { root.chat(text); text = "" }
          }
          Text {
            anchors.verticalCenter: parent.verticalCenter
            x: 10
            visible: chatInput.text === "" && !chatInput.activeFocus
            text: "Digite uma mensagem..."
            color: Color.muted
            font.pixelSize: 12
          }
          MouseArea { anchors.fill: parent; z: -1; onClicked: chatInput.forceActiveFocus() }
        }
        Rectangle {  // send
          id: sendBtn
          anchors.right: parent.right
          anchors.verticalCenter: parent.verticalCenter
          width: 30; height: 30; radius: 15
          color: Qt.rgba(Color.accent.r, Color.accent.g, Color.accent.b, 0.3)
          border.width: 1; border.color: Color.accent
          Text { anchors.centerIn: parent; text: "→"; color: Color.foreground; font.pixelSize: 14 }
          MouseArea {
            anchors.fill: parent
            cursorShape: Qt.PointingHandCursor
            onClicked: { root.chat(chatInput.text); chatInput.text = "" }
          }
        }
      }

      // chips + typed question + model (compact only)
      Item {
        id: footer
        visible: root.compact
        x: list.x + list.width + 28
        width: card.width - x - 16
        height: root.compact ? 112 : 0
        y: card.height - height - 12

        Row {
          id: chips
          spacing: 6
          Repeater {
            model: [
              { label: "Responder", act: "answer" },
              { label: "Esclarecer", act: "clarify" },
              { label: "Recap", act: "recap" },
              { label: "Pergunta de retorno", act: "followup" }
            ]
            delegate: Rectangle {
              required property var modelData
              width: chipText.implicitWidth + 22; height: 26; radius: 13
              color: chipArea.pressed ? Qt.rgba(Color.accent.r, Color.accent.g, Color.accent.b, 0.3)
                                      : Qt.rgba(Color.foreground.r, Color.foreground.g, Color.foreground.b, 0.07)
              border.width: 1
              border.color: Qt.rgba(Color.foreground.r, Color.foreground.g, Color.foreground.b, 0.15)
              Text { id: chipText; anchors.centerIn: parent; text: parent.modelData.label; color: Color.foreground; font.pixelSize: 11 }
              MouseArea {
                id: chipArea
                anchors.fill: parent
                cursorShape: Qt.PointingHandCursor
                onClicked: root.run(["omarchy-brain-voice", "listen", "answer", parent.modelData.act])
              }
            }
          }
        }

        Rectangle {  // typed question
          id: field
          y: 36
          width: parent.width
          height: 40
          radius: 10
          color: Qt.rgba(Color.foreground.r, Color.foreground.g, Color.foreground.b, 0.06)
          border.width: 1
          border.color: input.activeFocus ? Color.accent : Qt.rgba(Color.foreground.r, Color.foreground.g, Color.foreground.b, 0.12)
          TextInput {
            id: input
            anchors.fill: parent
            anchors.leftMargin: 12; anchors.rightMargin: 12
            verticalAlignment: TextInput.AlignVCenter
            color: Color.foreground
            font.pixelSize: 12
            clip: true
            selectByMouse: true
            onAccepted: { root.ask(text); text = "" }
          }
          Text {
            anchors.verticalCenter: parent.verticalCenter
            x: 12
            visible: input.text === "" && !input.activeFocus
            text: "Pergunte algo sobre a conversa..."
            color: Color.muted
            font.pixelSize: 12
          }
          MouseArea { anchors.fill: parent; z: -1; onClicked: input.forceActiveFocus() }
        }

        Row {  // model label + send
          y: 84
          width: parent.width
          Rectangle {
            width: modelText.implicitWidth + 22; height: 24; radius: 12
            color: Qt.rgba(Color.foreground.r, Color.foreground.g, Color.foreground.b, 0.07)
            Text { id: modelText; anchors.centerIn: parent; text: root.modelLabel || "Claude"; color: Color.muted; font.pixelSize: 11 }
          }
        }
        Rectangle {
          y: 80
          anchors.right: parent.right
          width: 32; height: 32; radius: 16
          color: Qt.rgba(Color.accent.r, Color.accent.g, Color.accent.b, 0.3)
          border.width: 1; border.color: Color.accent
          Text { anchors.centerIn: parent; text: "→"; color: Color.foreground; font.pixelSize: 15 }
          MouseArea {
            anchors.fill: parent
            cursorShape: Qt.PointingHandCursor
            onClicked: { root.ask(input.text); input.text = "" }
          }
        }
      }
    }
  }
}
