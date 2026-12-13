import Charts
import SwiftUI

struct ChartsView: View {
    @StateObject private var model = ChartsViewModel()

    var body: some View {
        VStack {
            Picker("Период", selection: $model.period) {
                ForEach(Period.allCases, id: \.self) { Text($0.rawValue) }
            }
            if model.isLoading {
                Text("Загрузка графиков").redacted(reason: .placeholder)
            } else if model.showRetry {
                Button("Повторить") { Task { await model.load() } }
            } else {
                Chart(model.points, id: \.date) {
                    BarMark(x: .value("День", $0.date), y: .value("Сумма", $0.amount))
                }
                Chart(model.points, id: \.category) {
                    SectorMark(angle: .value("Сумма", $0.amount))
                        .foregroundStyle(by: .value("Категория", $0.category))
                }
            }
        }
        .task { await model.load() }
    }
}
