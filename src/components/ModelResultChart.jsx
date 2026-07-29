function ModelResultChart({ actual = [], predicted = [], compact = false }) {
  if (!actual.length || !predicted.length) {
    return <p className="text-muted mb-0">此模型尚無可顯示的驗證價格資料。</p>;
  }

  const count = Math.min(actual.length, predicted.length);
  const actualValues = actual.slice(-count);
  const predictedValues = predicted.slice(-count);
  const values = [...actualValues, ...predictedValues];
  const min = Math.min(...values);
  const max = Math.max(...values);
  const range = max - min || 1;
  const width = 720;
  const height = compact ? 210 : 250;
  const padding = 26;
  const points = (series) =>
    series
      .map((value, index) => {
        const x = padding + (index / Math.max(1, count - 1)) * (width - padding * 2);
        const y = height - padding - ((value - min) / range) * (height - padding * 2);
        return `${x.toFixed(1)},${y.toFixed(1)}`;
      })
      .join(" ");

  return (
    <div className="price-chart-wrap">
      <div className="chart-legend">
        <span><i className="actual-dot" /> 實際股價</span>
        <span><i className="predicted-dot" /> 預測股價</span>
        <small>最近 {count} 個驗證交易日</small>
      </div>
      <svg
        className="price-chart"
        viewBox={`0 0 ${width} ${height}`}
        role="img"
        aria-label="實際與預測股價比較"
      >
        {[0, 1, 2, 3, 4].map((line) => {
          const y = padding + (line / 4) * (height - padding * 2);
          return (
            <line
              key={line}
              x1={padding}
              y1={y}
              x2={width - padding}
              y2={y}
              className="chart-grid-line"
            />
          );
        })}
        <polyline points={points(actualValues)} className="chart-line chart-line-actual" />
        <polyline points={points(predictedValues)} className="chart-line chart-line-predicted" />
      </svg>
      <div className="chart-axis-labels">
        <span>{min.toFixed(2)}</span>
        <span>{max.toFixed(2)}</span>
      </div>
    </div>
  );
}

export default ModelResultChart;
