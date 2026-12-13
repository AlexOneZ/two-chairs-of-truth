import Foundation

struct ChartPoint: Decodable {
    let date: Date
    let amount: Double
    let category: String
}

final class ChartsService {
    func load(period: Period, limit: Int) async throws -> [ChartPoint] {
        var components = URLComponents(string: "https://example.com/api/v1/charts")!
        components.queryItems = [
            URLQueryItem(name: "period", value: period.rawValue),
            URLQueryItem(name: "limit", value: String(limit))
        ]
        let (data, _) = try await URLSession.shared.data(from: components.url!)
        return try JSONDecoder().decode([ChartPoint].self, from: data)
    }
}
