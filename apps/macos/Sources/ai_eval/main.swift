import SwiftUI

struct Run: Codable, Identifiable {
    let id: String
    let status: String
    let prompt: String?
}

@main struct AppMain: App {
    var body: some Scene {
        WindowGroup { ContentView() }
    }
}

struct ContentView: View {
    @State private var server = "http://127.0.0.1:8000"
    @State private var runs: [Run] = []
    @State private var errorMessage = ""

    var body: some View {
        NavigationSplitView {
            VStack {
                TextField("Server URL", text: $server)
                    .textFieldStyle(.roundedBorder)
                Button("Refresh") { Task { await refresh() } }
                List(runs) { run in
                    Text(run.prompt ?? run.id).badge(run.status)
                }
            }
            .padding()
        } detail: {
            Text(errorMessage.isEmpty ? "Select a run" : errorMessage)
                .frame(minWidth: 420, minHeight: 300)
        }
    }

    func refresh() async {
        guard let url = URL(string: server + "/api/runs") else {
            errorMessage = "Invalid server URL"
            return
        }
        do {
            let (data, _) = try await URLSession.shared.data(from: url)
            runs = try JSONDecoder().decode([Run].self, from: data)
            errorMessage = ""
        } catch {
            errorMessage = "Could not connect: \(error.localizedDescription)"
        }
    }
}
