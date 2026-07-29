import Button from "react-bootstrap/Button";
import Badge from "react-bootstrap/Badge";
import ProgressBar from "react-bootstrap/ProgressBar";
import TheNavbar from "./NavBar";
import { useLocation, useNavigate } from "react-router-dom";
import { useEffect, useMemo, useState } from "react";
import { apiRequest } from "../utils/api";
import "../Styles/ModelPipelineTraining.css";

const statusLabels = {
  queued: "等待中",
  running: "訓練中",
  succeeded: "已完成",
  failed: "失敗",
};

function MetricBars({ values = [], kind }) {
  if (!values.length) return <p className="text-muted">完成訓練後顯示</p>;
  const max = Math.max(...values);
  return (
    <div className="metric-bars" aria-label={`${kind} history`}>
      {values.map((value, index) => (
        <div className="metric-bar-column" key={`${kind}-${index}`}>
          <div
            className={`metric-bar metric-bar-${kind}`}
            style={{ height: `${Math.max(12, (value / max) * 170)}px` }}
            title={`${value}`}
          />
          <small>{value}</small>
        </div>
      ))}
    </div>
  );
}

function PriceComparisonChart({ actual = [], predicted = [] }) {
  if (!actual.length || !predicted.length) {
    return <p className="text-muted">完成訓練後顯示價格比較</p>;
  }
  const count = Math.min(actual.length, predicted.length);
  const actualValues = actual.slice(-count);
  const predictedValues = predicted.slice(-count);
  const values = [...actualValues, ...predictedValues];
  const min = Math.min(...values);
  const max = Math.max(...values);
  const range = max - min || 1;
  const width = 720;
  const height = 250;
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
      <svg className="price-chart" viewBox={`0 0 ${width} ${height}`} role="img" aria-label="實際與預測股價比較">
        {[0, 1, 2, 3, 4].map((line) => {
          const y = padding + (line / 4) * (height - padding * 2);
          return <line key={line} x1={padding} y1={y} x2={width - padding} y2={y} className="chart-grid-line" />;
        })}
        <polyline points={points(actualValues)} className="chart-line chart-line-actual" />
        <polyline points={points(predictedValues)} className="chart-line chart-line-predicted" />
      </svg>
      <div className="chart-axis-labels"><span>{min.toFixed(2)}</span><span>{max.toFixed(2)}</span></div>
    </div>
  );
}

function ModelPipelineTraining() {
  const { state } = useLocation();
  const navigate = useNavigate();
  const [jobs, setJobs] = useState([]);
  const [selectedId, setSelectedId] = useState(state?.jobIds?.[0] || "");
  const [error, setError] = useState("");
  const requestedJobIds = useMemo(() => state?.jobIds || [], [state]);

  useEffect(() => {
    let active = true;
    const loadJobs = async () => {
      try {
        const result = requestedJobIds.length
          ? await Promise.all(
              requestedJobIds.map((jobId) => apiRequest(`/training-jobs/${jobId}`))
            )
          : (await apiRequest("/training-jobs")).jobs.slice(0, 30);
        if (active) {
          setJobs(result);
          if (!selectedId && result.length) setSelectedId(result[0].id);
          setError("");
        }
        return result;
      } catch (requestError) {
        if (active) setError(requestError.message);
        return [];
      }
    };

    loadJobs();
    const timer = window.setInterval(async () => {
      const result = await loadJobs();
      if (result.length && result.every((job) => ["succeeded", "failed"].includes(job.status))) {
        window.clearInterval(timer);
      }
    }, 900);

    return () => {
      active = false;
      window.clearInterval(timer);
    };
  }, [requestedJobIds, selectedId]);

  const selectedJob = jobs.find((job) => job.id === selectedId) || jobs[0];
  const hyperparameters = selectedJob?.hyperparameters || state?.hyper || {};

  return (
    <div>
      <TheNavbar />
      <main className="training-page">
        <header className="training-header">
          <div>
            <p className="prototype-eyebrow">MODEL TRAINING</p>
            <h2>模型訓練中心</h2>
            <p>即時查看訓練進度、驗證指標，以及實際與預測股價的差異。</p>
          </div>
          <Button variant="outline-dark" onClick={() => navigate("/ModelPipeline")}>
            建立另一批任務
          </Button>
        </header>

        {error && <div className="alert alert-danger">{error}</div>}

        <div className="training-layout">
          <aside className="training-job-list">
            {jobs.map((job) => (
              <button
                type="button"
                key={job.id}
                className={`training-job-card ${selectedJob?.id === job.id ? "active" : ""}`}
                onClick={() => setSelectedId(job.id)}
              >
                <strong>{job.model_id}</strong>
                <span>{job.model_name} · {job.stock}</span>
                <ProgressBar now={job.progress} label={`${job.progress}%`} />
              </button>
            ))}
          </aside>

          {!selectedJob && !error && (
            <section className="training-detail training-empty">
              <h3>目前沒有訓練紀錄</h3>
              <p>建立模型後，訓練結果與圖表會顯示在這裡。</p>
            </section>
          )}
          {selectedJob && (
            <section className="training-detail">
              <div className="training-summary-card">
                <div>
                  <p className="text-muted mb-1">模型編號</p>
                  <h3>{selectedJob.model_id}</h3>
                </div>
                <Badge bg={selectedJob.status === "succeeded" ? "success" : "warning"}>
                  {statusLabels[selectedJob.status]}
                </Badge>
              </div>

              <div className="training-progress-panel">
                <div className="d-flex justify-content-between">
                  <strong>訓練進度</strong>
                  <span>{selectedJob.progress}%</span>
                </div>
                <ProgressBar
                  animated={selectedJob.status === "running"}
                  striped={selectedJob.status === "running"}
                  variant="success"
                  now={selectedJob.progress}
                />
                <small className="text-muted">
                  背景執行真正的 {selectedJob.model_name} trainer，狀態與指標會保存至 MongoDB。
                </small>
              </div>

              {selectedJob.status === "succeeded" && (
                <article className="training-panel price-comparison-panel">
                  <div className="panel-heading">
                    <div><small>VALIDATION RESULT</small><h4>實際股價 vs. 預測股價</h4></div>
                    <span>驗證資料集</span>
                  </div>
                  <PriceComparisonChart
                    actual={selectedJob.metrics?.actual}
                    predicted={selectedJob.metrics?.predicted}
                  />
                </article>
              )}

              <div className="result-metric-grid">
                <div><span>方向準確率</span><strong>{selectedJob.metrics ? `${selectedJob.metrics.directional_accuracy}%` : "—"}</strong><small>漲跌方向判斷正確比例</small></div>
                <div><span>MAPE</span><strong>{selectedJob.metrics ? `${selectedJob.metrics.mape}%` : "—"}</strong><small>平均絕對百分比誤差</small></div>
                <div><span>MAE</span><strong>{selectedJob.metrics?.mae ?? "—"}</strong><small>平均絕對價格誤差</small></div>
                <div><span>MSE</span><strong>{selectedJob.metrics?.mse ?? "—"}</strong><small>均方誤差</small></div>
              </div>

              <div className="training-grid secondary-training-grid">
                <article className="training-panel">
                  <h4>Loss 趨勢</h4>
                  <MetricBars values={selectedJob.metrics?.loss_history} kind="loss" />
                </article>
                <article className="training-panel">
                  <h4>超參數</h4>
                  {Object.keys(hyperparameters).length ? (
                    <table className="table table-sm">
                      <tbody>
                        {Object.entries(hyperparameters).map(([key, value]) => (
                          <tr key={key}><td>{key}</td><td>{String(value)}</td></tr>
                        ))}
                      </tbody>
                    </table>
                  ) : <p className="text-muted">此模型沒有自訂超參數。</p>}
                </article>
              </div>

              <div className="training-actions">
                <Button
                  variant="warning"
                  disabled={selectedJob.status !== "succeeded"}
                  onClick={() => navigate("/DeploymentPipeline")}
                >
                  前往模型管理與部署
                </Button>
              </div>
            </section>
          )}
        </div>
      </main>
    </div>
  );
}

export default ModelPipelineTraining;
