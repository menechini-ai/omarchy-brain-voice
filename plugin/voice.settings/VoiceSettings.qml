import QtQuick
import Quickshell
import Quickshell.Io
import Quickshell.Wayland
import qs.Commons

// Settings card. All reads and writes go through `omarchy-brain-voice settings`,
// which validates every value and keeps the comments in config.toml. Nothing
// that decides billing (provider, API key) is ever offered here.
//
// Opened by `omarchy-brain-voice settings` (bound to Super+Alt+V), which writes
// a timestamp to settings.toggle; closed with Esc or the Fechar button. If
// anything changed, the voice service restarts once on close.
Item {
  id: root

  property bool open: false
  property bool dirty: false
  property var items: []
  property string note: ""

  readonly property string toggleFile: Quickshell.env("XDG_RUNTIME_DIR") + "/omarchy-brain-voice/settings.toggle"

  FileView {
    path: root.toggleFile
    watchChanges: true
    onFileChanged: reload()
    onLoaded: root.open ? root.close() : root.show()
  }

  function show() {
    note = ""
    dirty = false
    loader.exec(["omarchy-brain-voice", "settings", "get"])
    open = true
  }

  function close() {
    open = false
    if (dirty) {
      dirty = false
      restarter.exec(["omarchy-brain-voice", "settings", "restart"])
    }
  }

  function save(key, value) {
    note = ""
    setter.pendingKey = key
    setter.exec(["omarchy-brain-voice", "settings", "set", key, String(value)])
  }

  Process {
    id: loader
    stdout: StdioCollector {
      onStreamFinished: {
        try { root.items = JSON.parse(text).items } catch (e) { root.note = "Não consegui ler a configuração." }
      }
    }
  }

  Process {
    id: setter
    property string pendingKey: ""
    stderr: StdioCollector { id: setErr }
    onExited: (code) => {
      if (code === 0) { root.dirty = true; root.note = "Salvo. A voz reinicia ao fechar." }
      else root.note = setErr.text.trim() || "Não foi possível salvar."
      loader.exec(["omarchy-brain-voice", "settings", "get"])
    }
  }

  Process { id: restarter }

  PanelWindow {
    visible: root.open
    anchors { top: true; bottom: true; left: true; right: true }
    color: Qt.rgba(0, 0, 0, 0.35)
    WlrLayershell.namespace: "omarchy-brain-voice-settings"
    WlrLayershell.layer: WlrLayer.Overlay
    WlrLayershell.keyboardFocus: WlrKeyboardFocus.OnDemand
    exclusionMode: ExclusionMode.Ignore

    MouseArea { anchors.fill: parent; onClicked: root.close() }

    Rectangle {
      id: card
      anchors.centerIn: parent
      width: 560
      height: Math.min(parent.height - 120, header.height + col.implicitHeight + footer.height + 56)
      radius: 18
      color: Qt.rgba(Color.background.r, Color.background.g, Color.background.b, 0.94)
      border.width: 1
      border.color: Qt.rgba(Color.accent.r, Color.accent.g, Color.accent.b, 0.4)
      focus: true
      Keys.onEscapePressed: root.close()
      onVisibleChanged: if (visible) forceActiveFocus()

      MouseArea { anchors.fill: parent }  // clicks inside never close

      Text {
        id: header
        x: 24; y: 20
        text: "Configuração da voz"
        color: Color.foreground
        font.pixelSize: 17
        font.bold: true
      }

      Flickable {
        x: 24
        y: header.y + header.height + 14
        width: card.width - 48
        height: card.height - y - footer.height - 28
        contentHeight: col.implicitHeight
        clip: true

        Column {
          id: col
          width: parent.width
          spacing: 14

          Repeater {
            model: root.items
            delegate: Item {
              id: rowItem
              required property var modelData
              width: col.width
              height: titleText.height + helpText.height + ctrl.height + 14

              Text {
                id: titleText
                text: rowItem.modelData.label
                color: Color.foreground
                font.pixelSize: 13
                font.bold: true
              }
              Text {
                id: helpText
                y: titleText.height + 2
                width: parent.width
                text: rowItem.modelData.help
                color: Color.muted
                font.pixelSize: 11
                wrapMode: Text.WordWrap
              }

              Item {
                id: ctrl
                y: titleText.height + helpText.height + 10
                width: parent.width
                height: 30

                // choice: one chip per option
                Row {
                  visible: rowItem.modelData.kind === "choice"
                  spacing: 8
                  Repeater {
                    model: rowItem.modelData.kind === "choice" ? rowItem.modelData.choices : []
                    delegate: Rectangle {
                      required property var modelData
                      readonly property bool sel: modelData.value === rowItem.modelData.value
                      width: chipText.implicitWidth + 24
                      height: 30
                      radius: 15
                      color: sel ? Qt.rgba(Color.accent.r, Color.accent.g, Color.accent.b, 0.25)
                                 : Qt.rgba(Color.foreground.r, Color.foreground.g, Color.foreground.b, 0.06)
                      border.width: 1
                      border.color: sel ? Color.accent : Qt.rgba(Color.foreground.r, Color.foreground.g, Color.foreground.b, 0.15)
                      Text { id: chipText; anchors.centerIn: parent; text: parent.modelData.label; color: Color.foreground; font.pixelSize: 12 }
                      MouseArea {
                        anchors.fill: parent
                        cursorShape: Qt.PointingHandCursor
                        onClicked: if (!parent.sel) root.save(rowItem.modelData.key, parent.modelData.value)
                      }
                    }
                  }
                }

                // bool: one switch
                Rectangle {
                  visible: rowItem.modelData.kind === "bool"
                  width: 48; height: 26; radius: 13
                  color: rowItem.modelData.value ? Color.accent : Qt.rgba(Color.foreground.r, Color.foreground.g, Color.foreground.b, 0.15)
                  Rectangle {
                    width: 20; height: 20; radius: 10; y: 3
                    x: rowItem.modelData.value ? 25 : 3
                    color: Color.background
                    Behavior on x { NumberAnimation { duration: 140 } }
                  }
                  MouseArea {
                    anchors.fill: parent
                    cursorShape: Qt.PointingHandCursor
                    onClicked: root.save(rowItem.modelData.key, !rowItem.modelData.value)
                  }
                }

                // number: minus / value / plus
                Row {
                  visible: rowItem.modelData.kind === "number"
                  spacing: 10
                  Repeater {
                    model: ["−", "+"]
                    delegate: Rectangle {
                      required property string modelData
                      required property int index
                      x: index === 0 ? 0 : 90
                      width: 30; height: 30; radius: 15
                      color: Qt.rgba(Color.foreground.r, Color.foreground.g, Color.foreground.b, 0.08)
                      Text { anchors.centerIn: parent; text: parent.modelData; color: Color.foreground; font.pixelSize: 16 }
                      MouseArea {
                        anchors.fill: parent
                        cursorShape: Qt.PointingHandCursor
                        onClicked: {
                          const d = rowItem.modelData
                          const step = parent.index === 0 ? -d.step : d.step
                          const v = Math.max(d.min, Math.min(d.max, Number(d.value) + step))
                          root.save(d.key, Math.round(v * 100) / 100)
                        }
                      }
                    }
                  }
                  Text {
                    x: 40
                    width: 40
                    horizontalAlignment: Text.AlignHCenter
                    anchors.verticalCenter: parent.verticalCenter
                    text: String(rowItem.modelData.value)
                    color: Color.foreground
                    font.pixelSize: 13
                  }
                }
              }
            }
          }
        }
      }

      Item {
        id: footer
        anchors { left: parent.left; right: parent.right; bottom: parent.bottom }
        anchors.margins: 24
        height: 34
        Text {
          anchors.verticalCenter: parent.verticalCenter
          text: root.note
          color: root.note.indexOf("Salvo") === 0 ? Color.muted : Color.urgent
          font.pixelSize: 11
        }
        Rectangle {
          anchors.right: parent.right
          width: 80; height: 30; radius: 15
          color: Qt.rgba(Color.accent.r, Color.accent.g, Color.accent.b, 0.25)
          border.width: 1; border.color: Color.accent
          Text { anchors.centerIn: parent; text: "Fechar"; color: Color.foreground; font.pixelSize: 12 }
          MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: root.close() }
        }
      }
    }
  }
}
