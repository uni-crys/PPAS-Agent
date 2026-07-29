import Button from "react-bootstrap/Button";
import Badge from "react-bootstrap/Badge";
import ProgressBar from "react-bootstrap/ProgressBar";
import TheNavbar from "./NavBar";
import { useLocation, useNavigate } from "react-router-dom";
import { useEffect, useMemo, useState } from "react";
import { apiRequest } from "../utils/api";
import ModelResultChart from "../components/ModelResultChart";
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

function ModelPipelineTraining() {
  const { state } = useLocation();
  const navigate = useNavigate();
  const [jobs, setJobs] = useState([]);
  const [selectedId, setSelectedId] = useState(state?.jobIds?.[0] || "");
  const [error, setError] = useState("");
  const [completedCount, setCompletedCount] = useState(0);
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
          const activeJobs = result.filter((job) => job.status !== "succeeded");
          setJobs(activeJobs);
          setCompletedCount(result.length - activeJobs.length);
          setSelectedId((current) =>
            activeJobs.some((job) => job.id === current)
              ? current
              : activeJobs[0]?.id || ""
          );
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
  }, [requestedJobIds]);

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
            <p>集中查看等待中、訓練中與失敗的任務；完成後會自動移至模型管理。</p>
          </div>
          <Button variant="outline-dark" onClick={() => navigate("/ModelPipeline")}>
            建立另一批任務
          </Button>
        </header>

        {error && <div className="alert alert-danger">{error}</div>}
        {completedCount > 0 && jobs.length === 0 && (
          <div className="training-complete-banner">
            <div>
              <span>✓</span>
              <div><strong>訓練已完成</strong><small>{completedCount} 個模型已移至模型管理，可查看完整評估圖表。</small></div>
            </div>
            <Button variant="success" onClick={() => navigate("/DeploymentPipeline")}>
              前往模型管理
            </Button>
          </div>
        )}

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

          {!selectedJob && !error && completedCount === 0 && (
            <section className="training-detail training-empty">
              <h3>目前沒有進行中的任務</h3>
              <p>建立模型後，等待與訓練進度會顯示在這裡。</p>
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
                  <ModelResultChart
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
