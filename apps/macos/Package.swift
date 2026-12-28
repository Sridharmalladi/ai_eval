// swift-tools-version: 5.9
import PackageDescription

let package = Package(name: "AIEvalStudio", platforms: [.macOS(.v13)], products: [.executable(name: "AIEvalStudio", targets: ["AIEvalStudio"])], targets: [.executableTarget(name: "AIEvalStudio")])
