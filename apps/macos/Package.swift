// swift-tools-version: 5.9
import PackageDescription

let package = Package(name: "ai_eval", platforms: [.macOS(.v13)], products: [.executable(name: "ai_eval", targets: ["ai_eval"])], targets: [.executableTarget(name: "ai_eval")])
