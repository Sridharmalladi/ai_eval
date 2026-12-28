import SwiftUI

struct Run: Codable, Identifiable { let id: String; let status: String; let prompt: String? }

@main struct AIEvalStudio: App {
    var body: some Scene { WindowGroup { ContentView() } }
}

struct ContentView: View {
    @State private var server = "http://127.0.0.1:8000"
    @State private var runs: [Run] = []
    @State private var error = ""
    var body: some View {
        NavigationSplitView { VStack { TextField("Server URL", text: $server).textFieldStyle(.roundedBorder); Button("Refresh") { Task { await refresh() } }; List(runs) { run in Text(run.prompt ?? run.id).badge(run.status) } }.padding() } detail: { Text(error.isEmpty ? "Select a run" : error).frame(minWidth: 420, minHeight: 300) }
    }
    func refresh() async {
        guard let url = URL(string: server + "/api/runs") else { error = "Invalid server URL"; return }
        do { let (data, _) = try await URLSession.shared.data(from: url); runs = try JSONDecoder().decode([Run].self, from: data); error = "" } catch { error = "Could not connect: \(error.localizedDescription)" }
    }
}
