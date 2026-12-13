import Foundation

@MainActor
final class ChartsViewModel: ObservableObject {
    static let pageSize = 50

    @Published var period: Period = .week
    @Published private(set) var points: [ChartPoint] = []
    @Published private(set) var isLoading = false
    @Published private(set) var showRetry = false

    private var loadCount = 0
    private let service = ChartsService()

    func load() async {
        isLoading = true
        showRetry = false
        loadCount += 1
        do {
            points = try await service.load(period: period, limit: Self.pageSize)
        } catch {
            showRetry = true
        }
        isLoading = false
    }
}
