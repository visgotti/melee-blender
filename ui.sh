#!/bin/bash
# Melee Extractor GUI Launcher
# Compiles native UI on first run, then launches it

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BUILD_DIR="$SCRIPT_DIR/.build"
APP_BUNDLE="$BUILD_DIR/MeleeExtractor.app"

build_macos_app() {
    echo "Building native macOS app (first run only)..."
    mkdir -p "$BUILD_DIR"
    
    # Embedded Swift source code
    cat > "$BUILD_DIR/main.swift" << 'SWIFT_EOF'
import Cocoa

class AppDelegate: NSObject, NSApplicationDelegate {
    var window: NSWindow!
    var dropView: DropView!
    var logView: NSTextView!
    var scrollView: NSScrollView!
    var statusLabel: NSTextField!
    var process: Process?
    
    func applicationDidFinishLaunching(_ notification: Notification) {
        let windowRect = NSRect(x: 0, y: 0, width: 600, height: 500)
        window = NSWindow(contentRect: windowRect, styleMask: [.titled, .closable, .miniaturizable, .resizable], backing: .buffered, defer: false)
        window.title = "Melee Blender Extractor"
        window.center()
        window.minSize = NSSize(width: 400, height: 300)
        
        let contentView = NSView(frame: windowRect)
        contentView.wantsLayer = true
        window.contentView = contentView
        
        dropView = DropView(frame: NSRect(x: 20, y: windowRect.height - 140, width: windowRect.width - 40, height: 120))
        dropView.autoresizingMask = [.width, .minYMargin]
        dropView.onDrop = { [weak self] path in self?.startExtraction(isoPath: path) }
        contentView.addSubview(dropView)
        
        statusLabel = NSTextField(labelWithString: "Ready")
        statusLabel.frame = NSRect(x: 20, y: windowRect.height - 165, width: windowRect.width - 40, height: 20)
        statusLabel.autoresizingMask = [.width, .minYMargin]
        statusLabel.font = NSFont.systemFont(ofSize: 12)
        statusLabel.textColor = .secondaryLabelColor
        contentView.addSubview(statusLabel)
        
        scrollView = NSScrollView(frame: NSRect(x: 20, y: 50, width: windowRect.width - 40, height: windowRect.height - 220))
        scrollView.autoresizingMask = [.width, .height]
        scrollView.hasVerticalScroller = true
        scrollView.borderType = .bezelBorder
        
        logView = NSTextView(frame: scrollView.bounds)
        logView.autoresizingMask = [.width, .height]
        logView.isEditable = false
        logView.font = NSFont.monospacedSystemFont(ofSize: 11, weight: .regular)
        logView.backgroundColor = NSColor(white: 0.1, alpha: 1.0)
        logView.textColor = .white
        scrollView.documentView = logView
        contentView.addSubview(scrollView)
        
        let clearButton = NSButton(frame: NSRect(x: windowRect.width - 100, y: 15, width: 80, height: 25))
        clearButton.title = "Clear Log"
        clearButton.bezelStyle = .rounded
        clearButton.autoresizingMask = [.minXMargin, .maxYMargin]
        clearButton.target = self
        clearButton.action = #selector(clearLog)
        contentView.addSubview(clearButton)
        
        window.makeKeyAndOrderFront(nil)
        NSApp.activate(ignoringOtherApps: true)
    }
    
    @objc func clearLog() { logView.string = "" }
    
    func appendLog(_ text: String) {
        DispatchQueue.main.async { [weak self] in
            guard let self = self else { return }
            let attr = NSAttributedString(string: text, attributes: [.font: NSFont.monospacedSystemFont(ofSize: 11, weight: .regular), .foregroundColor: NSColor.white])
            self.logView.textStorage?.append(attr)
            self.logView.scrollToEndOfDocument(nil)
        }
    }
    
    func setStatus(_ text: String, color: NSColor = .secondaryLabelColor) {
        DispatchQueue.main.async { [weak self] in self?.statusLabel.stringValue = text; self?.statusLabel.textColor = color }
    }
    
    func startExtraction(isoPath: String) {
        let bundle = Bundle.main.bundlePath
        let appDir = (bundle as NSString).deletingLastPathComponent.replacingOccurrences(of: "/.build", with: "")
        
        var pythonPath = "\(appDir)/.venv/bin/python"
        if !FileManager.default.fileExists(atPath: pythonPath) { pythonPath = "/usr/bin/python3" }
        if !FileManager.default.fileExists(atPath: pythonPath) { pythonPath = "/usr/local/bin/python3" }
        
        let scriptPath = "\(appDir)/cross-platform/melee_exporter.py"
        guard FileManager.default.fileExists(atPath: scriptPath) else {
            appendLog("ERROR: melee_exporter.py not found at \(scriptPath)\n")
            setStatus("Error: Script not found", color: .systemRed)
            return
        }
        
        process?.terminate()
        setStatus("Extracting...", color: .systemOrange)
        appendLog("Starting extraction...\nISO: \(isoPath)\nPython: \(pythonPath)\n\n")
        
        process = Process()
        process?.executableURL = URL(fileURLWithPath: pythonPath)
        process?.arguments = [scriptPath, isoPath, "--no-blender"]
        process?.currentDirectoryURL = URL(fileURLWithPath: appDir)
        
        let pipe = Pipe()
        process?.standardOutput = pipe
        process?.standardError = pipe
        
        pipe.fileHandleForReading.readabilityHandler = { [weak self] handle in
            let data = handle.availableData
            if let text = String(data: data, encoding: .utf8), !text.isEmpty { self?.appendLog(text) }
        }
        
        process?.terminationHandler = { [weak self] proc in
            DispatchQueue.main.async {
                pipe.fileHandleForReading.readabilityHandler = nil
                if proc.terminationStatus == 0 {
                    self?.setStatus("Extraction complete!", color: .systemGreen)
                    self?.appendLog("\n✓ Extraction complete!\n")
                } else {
                    self?.setStatus("Extraction failed", color: .systemRed)
                    self?.appendLog("\n✗ Extraction failed with code: \(proc.terminationStatus)\n")
                }
            }
        }
        
        do { try process?.run() } catch { appendLog("ERROR: \(error)\n"); setStatus("Error", color: .systemRed) }
    }
    
    func applicationShouldTerminateAfterLastWindowClosed(_ sender: NSApplication) -> Bool { return true }
}

class DropView: NSView {
    var onDrop: ((String) -> Void)?
    var isDragOver = false { didSet { needsDisplay = true } }
    
    override init(frame: NSRect) {
        super.init(frame: frame)
        registerForDraggedTypes([.fileURL])
        wantsLayer = true
        layer?.cornerRadius = 10
    }
    required init?(coder: NSCoder) { fatalError() }
    
    override func draw(_ dirtyRect: NSRect) {
        (isDragOver ? NSColor.systemBlue.withAlphaComponent(0.3) : NSColor.windowBackgroundColor).setFill()
        let path = NSBezierPath(roundedRect: bounds.insetBy(dx: 2, dy: 2), xRadius: 10, yRadius: 10)
        path.fill()
        (isDragOver ? NSColor.systemBlue : NSColor.separatorColor).setStroke()
        path.lineWidth = 2
        path.setLineDash([8, 4], count: 2, phase: 0)
        path.stroke()
        
        let text = "Drop Melee ISO Here"
        let attrs: [NSAttributedString.Key: Any] = [.font: NSFont.systemFont(ofSize: 18, weight: .medium), .foregroundColor: isDragOver ? NSColor.systemBlue : NSColor.secondaryLabelColor]
        let size = text.size(withAttributes: attrs)
        text.draw(at: NSPoint(x: (bounds.width - size.width) / 2, y: (bounds.height - size.height) / 2), withAttributes: attrs)
    }
    
    override func draggingEntered(_ sender: NSDraggingInfo) -> NSDragOperation {
        if let urls = sender.draggingPasteboard.readObjects(forClasses: [NSURL.self]) as? [URL], urls.contains(where: { $0.pathExtension.lowercased() == "iso" }) {
            isDragOver = true; return .copy
        }
        return []
    }
    override func draggingExited(_ sender: NSDraggingInfo?) { isDragOver = false }
    override func draggingEnded(_ sender: NSDraggingInfo) { isDragOver = false }
    override func performDragOperation(_ sender: NSDraggingInfo) -> Bool {
        isDragOver = false
        if let urls = sender.draggingPasteboard.readObjects(forClasses: [NSURL.self]) as? [URL] {
            for url in urls { if url.pathExtension.lowercased() == "iso" { onDrop?(url.path); return true } }
        }
        return false
    }
}

let app = NSApplication.shared
let delegate = AppDelegate()
app.delegate = delegate
app.run()
SWIFT_EOF

    # Compile
    swiftc -O -o "$BUILD_DIR/MeleeExtractor" "$BUILD_DIR/main.swift" -framework Cocoa
    
    # Create app bundle
    mkdir -p "$APP_BUNDLE/Contents/MacOS" "$APP_BUNDLE/Contents/Resources"
    mv "$BUILD_DIR/MeleeExtractor" "$APP_BUNDLE/Contents/MacOS/"
    
    cat > "$APP_BUNDLE/Contents/Info.plist" << 'PLIST_EOF'
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>CFBundleName</key><string>MeleeExtractor</string>
    <key>CFBundleExecutable</key><string>MeleeExtractor</string>
    <key>CFBundlePackageType</key><string>APPL</string>
    <key>LSMinimumSystemVersion</key><string>10.15</string>
    <key>NSHighResolutionCapable</key><true/>
</dict>
</plist>
PLIST_EOF
    
    echo -n "APPL????" > "$APP_BUNDLE/Contents/PkgInfo"
    rm -f "$BUILD_DIR/main.swift"
    echo "Build complete!"
}

build_linux_gui() {
    # Linux uses Python Tkinter - no compilation needed
    cat > "$BUILD_DIR/gui.py" << 'PYTHON_EOF'
#!/usr/bin/env python3
import os, sys, subprocess, threading
from pathlib import Path

SCRIPT_DIR = Path(__file__).parent.parent

def find_python():
    venv = SCRIPT_DIR / ".venv" / "bin" / "python"
    return str(venv) if venv.exists() else sys.executable

try:
    import tkinter as tk
    from tkinter import ttk, filedialog, scrolledtext
except ImportError:
    print("Tkinter not available. Use ./extract.sh instead.")
    sys.exit(1)

class GUI:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Melee Blender Extractor")
        self.root.geometry("650x500")
        self.process = None
        self.setup_ui()
    
    def setup_ui(self):
        main = ttk.Frame(self.root, padding="10")
        main.pack(fill=tk.BOTH, expand=True)
        
        drop = ttk.Frame(main, relief="groove", borderwidth=2)
        drop.pack(fill=tk.X, pady=(0, 10))
        
        self.drop_label = ttk.Label(drop, text="Click to Select Melee ISO", font=("Helvetica", 14), anchor="center", padding=30)
        self.drop_label.pack(fill=tk.BOTH, expand=True)
        self.drop_label.bind("<Button-1>", self.select_file)
        
        self.status_var = tk.StringVar(value="Ready")
        ttk.Label(main, textvariable=self.status_var).pack(fill=tk.X, pady=(0, 5))
        
        self.log = scrolledtext.ScrolledText(main, wrap=tk.WORD, font=("Courier", 10), bg="#1e1e1e", fg="#fff")
        self.log.pack(fill=tk.BOTH, expand=True)
        self.log.config(state=tk.DISABLED)
        
        btn = ttk.Frame(main)
        btn.pack(fill=tk.X, pady=(10, 0))
        ttk.Button(btn, text="Clear", command=self.clear).pack(side=tk.RIGHT)
        ttk.Button(btn, text="Select ISO", command=self.select_file).pack(side=tk.RIGHT, padx=(0,5))
    
    def select_file(self, e=None):
        f = filedialog.askopenfilename(title="Select Melee ISO", filetypes=[("ISO", "*.iso"), ("All", "*.*")])
        if f: self.start(f)
    
    def log_add(self, t):
        self.log.config(state=tk.NORMAL)
        self.log.insert(tk.END, t)
        self.log.see(tk.END)
        self.log.config(state=tk.DISABLED)
    
    def clear(self):
        self.log.config(state=tk.NORMAL)
        self.log.delete(1.0, tk.END)
        self.log.config(state=tk.DISABLED)
    
    def start(self, iso):
        if self.process and self.process.poll() is None: return
        py = find_python()
        script = SCRIPT_DIR / "cross-platform" / "melee_exporter.py"
        if not script.exists(): self.log_add("ERROR: Script not found\n"); return
        
        self.status_var.set("Extracting...")
        self.log_add(f"ISO: {iso}\n\n")
        
        def run():
            self.process = subprocess.Popen([py, str(script), iso, "--no-blender"], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, cwd=str(SCRIPT_DIR), text=True, bufsize=1)
            for line in self.process.stdout: self.root.after(0, lambda l=line: self.log_add(l))
            self.process.wait()
            if self.process.returncode == 0:
                self.root.after(0, lambda: self.status_var.set("Complete!"))
            else:
                self.root.after(0, lambda: self.status_var.set("Failed"))
        
        threading.Thread(target=run, daemon=True).start()
    
    def run(self): self.root.mainloop()

GUI().run()
PYTHON_EOF
}

case "$(uname -s)" in
    Darwin*)
        if [ ! -d "$APP_BUNDLE" ]; then
            if ! command -v swiftc &> /dev/null; then
                echo "Swift compiler not found. Install Xcode Command Line Tools:"
                echo "  xcode-select --install"
                exit 1
            fi
            build_macos_app
        fi
        open "$APP_BUNDLE"
        ;;
    Linux*)
        mkdir -p "$BUILD_DIR"
        build_linux_gui
        PYTHON=""
        if [ -f "$SCRIPT_DIR/.venv/bin/python" ]; then PYTHON="$SCRIPT_DIR/.venv/bin/python"
        elif command -v python3 &> /dev/null; then PYTHON="python3"
        elif command -v python &> /dev/null; then PYTHON="python"
        else echo "Python not found"; exit 1; fi
        "$PYTHON" "$BUILD_DIR/gui.py"
        ;;
    *)
        echo "Unknown OS. Use extract.sh for CLI."
        exit 1
        ;;
esac
