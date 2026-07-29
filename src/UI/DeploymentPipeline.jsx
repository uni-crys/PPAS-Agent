import { useCallback, useEffect, useMemo, useState } from "react";
import Button from "react-bootstrap/Button";
import Badge from "react-bootstrap/Badge";
import Form from "react-bootstrap/Form";
import Modal from "react-bootstrap/Modal";
import Spinner from "react-bootstrap/Spinner";
import Table from "react-bootstrap/Table";
import TheNavbar from "./NavBar";
import { apiRequest } from "../utils/api";
import ModelResultChart from "../components/ModelResultChart";
import "../Styles/DeploymentPipeline.css";

function DeploymentPipeline() {
  const [models, setModels] = useState([]);
  const [modelType, setModelType] = useState("ALL");
  const [stock, setStock] = useState("ALL");
  const [sort, setSort] = useState("newest");
  const [selectedModel, setSelectedModel] = useState(null);
  const [loading, setLoading] = useState(true);
  const [busyId, setBusyId] = useState("");
  const [error, setError] = useState("");

  const loadModels = useCallback(async () => {
    setLoading(true);
    try {
      const result = await apiRequest("/models");
      setModels(result.models);
      setError("");
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadModels();
  }, [loadModels]);

  const visibleModels = useMemo(() => {
    const filtered = models.filter(
      (model) =>
        (modelType === "ALL" || model.model_type === modelType) &&
        (stock === "ALL" || model.stock === stock)
    );
    return [...filtered].sort((a, b) => {
      if (sort === "accuracy") {
        return (b.metrics?.accuracy || 0) - (a.metrics?.accuracy || 0);
      }
      if (sort === "mse") {
        return (a.metrics?.mse ?? Infinity) - (b.metrics?.mse ?? Infinity);
      }
      return new Date(b.created_at) - new Date(a.created_at);
    });
  }, [models, modelType, stock, sort]);

  const mutateModel = async (model, operation) => {
    setBusyId(model.id);
    setError("");
    try {
      if (operation === "delete") {
        await apiRequest(`/models/${model.id}`, { method: "DELETE" });
      } else {
        await apiRequest(`/models/${model.id}/${operation}`, { method: "POST" });
      }
      await loadModels();
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setBusyId("");
    }
  };

  return (
    <div>
      <TheNavbar />
      <main className="model-management-page">
        <header className="management-header">
          <div>
            <p className="prototype-eyebrow">MODEL REGISTRY</p>
            <h2>模型管理與部署</h2>
            <p>管理已完成與訓練中的模型，並控制推論服務狀態。</p>
          </div>
          <Button variant="outline-dark" onClick={loadModels}>重新整理</Button>
        </header>

        <section className="management-filters">
          <Form.Group>
            <Form.Label>模型類型</Form.Label>
            <Form.Select value={modelType} onChange={(event) => setModelType(event.target.value)}>
              <option value="ALL">全部模型</option>
              <option value="TR">Transformer</option>
              <option value="NN">2-Layer Neural Network</option>
              <option value="LR">Linear Regression</option>
              <option value="AR">ARIMA</option>
            </Form.Select>
          </Form.Group>
          <Form.Group>
            <Form.Label>股票</Form.Label>
            <Form.Select value={stock} onChange={(event) => setStock(event.target.value)}>
              <option value="ALL">全部股票</option>
              {["0050", "0052", "0056", "00632R", "00679B", "00878"].map((item) => (
                <option value={item} key={item}>{item}</option>
              ))}
            </Form.Select>
          </Form.Group>
          <Form.Group>
            <Form.Label>排序</Form.Label>
            <Form.Select value={sort} onChange={(event) => setSort(event.target.value)}>
              <option value="newest">建立時間：新到舊</option>
              <option value="accuracy">Accuracy：高到低</option>
              <option value="mse">MSE：低到高</option>
            </Form.Select>
          </Form.Group>
        </section>

        {error && <div className="alert alert-danger">{error}</div>}

        <section className="management-table-card">
          {loading ? (
            <div className="management-empty"><Spinner animation="border" /> 載入模型中</div>
          ) : visibleModels.length === 0 ? (
            <div className="management-empty">
              <h4>目前沒有模型</h4>
              <p>請先到模型訓練頁建立一批訓練任務。</p>
            </div>
          ) : (
            <Table responsive hover className="align-middle mb-0">
              <thead>
                <tr>
                  <th>模型</th><th>股票</th><th>訓練狀態</th><th>部署狀態</th>
                  <th>Accuracy</th><th>MSE</th><th>建立時間</th><th>操作</th>
                </tr>
              </thead>
              <tbody>
                {visibleModels.map((model) => (
                  <tr key={model.id}>
                    <td><strong>{model.id}</strong><small>{model.model_name}</small></td>
                    <td>{model.stock}</td>
                    <td>
                      <Badge bg={model.status === "ready" ? "success" : "warning"}>
                        {model.status === "ready" ? "可部署" : "訓練中"}
                      </Badge>
                    </td>
                    <td>
                      <Badge bg={model.deployment_status === "online" ? "primary" : "secondary"}>
                        {model.deployment_status === "online" ? "已上線" : "未部署"}
                      </Badge>
                    </td>
                    <td>{model.metrics?.accuracy ?? "—"}</td>
                    <td>{model.metrics?.mse ?? "—"}</td>
                    <td>{new Date(model.created_at).toLocaleString("zh-TW")}</td>
                    <td>
                      <div className="management-actions">
                        <Button size="sm" variant="outline-secondary" onClick={() => setSelectedModel(model)}>
                          詳情
                        </Button>
                        {model.deployment_status === "online" ? (
                          <Button size="sm" variant="warning" disabled={busyId === model.id}
                            onClick={() => mutateModel(model, "undeploy")}>下架</Button>
                        ) : (
                          <Button size="sm" variant="success"
                            disabled={model.status !== "ready" || busyId === model.id}
                            onClick={() => mutateModel(model, "deploy")}>部署</Button>
                        )}
                        <Button size="sm" variant="outline-danger"
                          disabled={model.deployment_status === "online" || busyId === model.id}
                          onClick={() => mutateModel(model, "delete")}>刪除</Button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </Table>
          )}
        </section>
      </main>

      <Modal show={Boolean(selectedModel)} onHide={() => setSelectedModel(null)} size="xl" centered scrollable>
        <Modal.Header closeButton>
          <Modal.Title>
            <small className="detail-modal-eyebrow">MODEL PERFORMANCE</small>
            模型詳情與訓練結果
          </Modal.Title>
        </Modal.Header>
        <Modal.Body>
          {selectedModel && (
            <div className="model-detail-content">
              <div className="model-detail-grid">
                <div><span>模型編號</span><strong>{selectedModel.id}</strong></div>
                <div><span>資料區間</span><strong>{selectedModel.training_period.start} ～ {selectedModel.training_period.end}</strong></div>
                <div><span>模型／股票</span><strong>{selectedModel.model_name} · {selectedModel.stock}</strong></div>
                <div><span>建立者／備註</span><strong>{selectedModel.user} · {selectedModel.note || "無備註"}</strong></div>
              </div>

              <section className="detail-result-section">
                <div className="detail-section-heading">
                  <div><small>VALIDATION METRICS</small><h5>模型驗證表現</h5></div>
                  <Badge bg={selectedModel.status === "ready" ? "success" : "secondary"}>
                    {selectedModel.status === "ready" ? "訓練完成" : selectedModel.status}
                  </Badge>
                </div>
                <div className="detail-metric-grid">
                  <div><span>方向準確率</span><strong>{selectedModel.metrics ? `${selectedModel.metrics.directional_accuracy}%` : "—"}</strong><small>漲跌方向判斷</small></div>
                  <div><span>MAPE</span><strong>{selectedModel.metrics ? `${selectedModel.metrics.mape}%` : "—"}</strong><small>平均百分比誤差</small></div>
                  <div><span>MAE</span><strong>{selectedModel.metrics?.mae ?? "—"}</strong><small>平均價格誤差</small></div>
                  <div><span>MSE</span><strong>{selectedModel.metrics?.mse ?? "—"}</strong><small>均方誤差</small></div>
                </div>
                <div className="detail-chart-card">
                  <ModelResultChart
                    actual={selectedModel.metrics?.actual}
                    predicted={selectedModel.metrics?.predicted}
                    compact
                  />
                </div>
              </section>

              <section className="detail-parameters">
                <span>訓練超參數</span>
                <pre>{JSON.stringify(selectedModel.hyperparameters, null, 2)}</pre>
              </section>
            </div>
          )}
        </Modal.Body>
      </Modal>
    </div>
  );
}

export default DeploymentPipeline;
