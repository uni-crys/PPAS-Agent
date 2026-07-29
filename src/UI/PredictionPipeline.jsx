import { useCallback, useEffect, useMemo, useState } from "react";
import Button from "react-bootstrap/Button";
import Badge from "react-bootstrap/Badge";
import Form from "react-bootstrap/Form";
import Spinner from "react-bootstrap/Spinner";
import TheNavbar from "./NavBar";
import { apiRequest } from "../utils/api";
import "../Styles/PredictionPipeline.css";

const today = new Date().toISOString().slice(0, 10);
const createBlock = () => ({
  id: crypto.randomUUID(),
  modelType: "TR",
  stock: "0050",
  modelId: "",
  targetDate: today,
  result: null,
  loading: false,
  error: "",
});

function PredictionPipeline() {
  const [models, setModels] = useState([]);
  const [blocks, setBlocks] = useState([createBlock()]);
  const [loading, setLoading] = useState(true);
  const [pageError, setPageError] = useState("");

  const loadModels = useCallback(async () => {
    setLoading(true);
    try {
      const response = await apiRequest("/models?deployment_status=online");
      setModels(response.models);
      setPageError("");
    } catch (error) {
      setPageError(error.message);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadModels();
  }, [loadModels]);

  const updateBlock = (id, patch) => {
    setBlocks((current) =>
      current.map((block) => (block.id === id ? { ...block, ...patch } : block))
    );
  };

  const predict = async (block) => {
    if (!block.modelId) {
      updateBlock(block.id, { error: "請先選擇已部署模型" });
      return;
    }
    updateBlock(block.id, { loading: true, error: "", result: null });
    try {
      const result = await apiRequest("/predictions", {
        method: "POST",
        body: JSON.stringify({
          model_id: block.modelId,
          target_date: block.targetDate,
        }),
      });
      updateBlock(block.id, { loading: false, result });
    } catch (error) {
      updateBlock(block.id, { loading: false, error: error.message });
    }
  };

  return (
    <div>
      <TheNavbar />
      <main className="prediction-page">
        <header className="prediction-header">
          <div>
            <p className="prototype-eyebrow">MODEL INFERENCE</p>
            <h2>股價預測工作台</h2>
            <p>最多並排比較四個已部署模型的預測結果。</p>
          </div>
          <div className="prediction-header-actions">
            <Button variant="outline-dark" onClick={loadModels}>重新整理模型</Button>
            <Button variant="warning" disabled={blocks.length >= 4}
              onClick={() => setBlocks((current) => [...current, createBlock()])}>
              新增比較
            </Button>
          </div>
        </header>

        {pageError && <div className="alert alert-danger">{pageError}</div>}
        {!loading && models.length === 0 && (
          <div className="alert alert-warning">
            目前沒有已部署模型。請先到「模型管理與部署」將完成訓練的模型上線。
          </div>
        )}

        <div className="prediction-grid">
          {blocks.map((block, index) => (
            <PredictionCard
              key={block.id}
              block={block}
              index={index}
              models={models}
              loadingModels={loading}
              onChange={(patch) => updateBlock(block.id, patch)}
              onPredict={() => predict(block)}
              onRemove={() => setBlocks((current) => current.filter((item) => item.id !== block.id))}
              canRemove={blocks.length > 1}
            />
          ))}
        </div>
      </main>
    </div>
  );
}

function PredictionCard({
  block,
  index,
  models,
  loadingModels,
  onChange,
  onPredict,
  onRemove,
  canRemove,
}) {
  const compatibleModels = useMemo(
    () => models.filter(
      (model) => model.model_type === block.modelType && model.stock === block.stock
    ),
    [models, block.modelType, block.stock]
  );

  const changeSelection = (patch) => onChange({ ...patch, modelId: "", result: null, error: "" });

  return (
    <article className="prediction-card">
      <div className="prediction-card-header">
        <div><small>比較項目 {index + 1}</small><h4>{block.stock} 預測</h4></div>
        {canRemove && <Button size="sm" variant="link" className="text-danger" onClick={onRemove}>移除</Button>}
      </div>

      <Form.Group className="mb-3">
        <Form.Label>模型類型</Form.Label>
        <Form.Select value={block.modelType}
          onChange={(event) => changeSelection({ modelType: event.target.value })}>
          <option value="TR">Transformer</option>
          <option value="NN">2-Layer Neural Network</option>
          <option value="LR">Linear Regression</option>
          <option value="AR">ARIMA</option>
        </Form.Select>
      </Form.Group>

      <Form.Group className="mb-3">
        <Form.Label>股票</Form.Label>
        <Form.Select value={block.stock}
          onChange={(event) => changeSelection({ stock: event.target.value })}>
          {["0050", "0052", "0056", "00632R", "00679B", "00878"].map((stock) => (
            <option key={stock} value={stock}>{stock}</option>
          ))}
        </Form.Select>
      </Form.Group>

      <Form.Group className="mb-3">
        <Form.Label>已部署模型</Form.Label>
        <Form.Select value={block.modelId}
          disabled={loadingModels || compatibleModels.length === 0}
          onChange={(event) => onChange({ modelId: event.target.value, result: null, error: "" })}>
          <option value="">{loadingModels ? "載入中…" : compatibleModels.length ? "請選擇模型" : "沒有符合的已部署模型"}</option>
          {compatibleModels.map((model) => (
            <option key={model.id} value={model.id}>{model.id}</option>
          ))}
        </Form.Select>
      </Form.Group>

      <Form.Group className="mb-3">
        <Form.Label>預測日期</Form.Label>
        <Form.Control type="date" min={today} value={block.targetDate}
          onChange={(event) => onChange({ targetDate: event.target.value, result: null })} />
      </Form.Group>

      <Button className="w-100" variant="warning" onClick={onPredict}
        disabled={block.loading || !block.modelId}>
        {block.loading ? <><Spinner size="sm" /> 預測中</> : "執行預測"}
      </Button>

      {block.error && <div className="alert alert-danger mt-3 mb-0">{block.error}</div>}
      {block.result && <PredictionResult result={block.result} />}
    </article>
  );
}

function PredictionResult({ result }) {
  const positive = result.predicted_change_percent >= 0;
  return (
    <div className="prediction-result">
      <div className="prediction-result-title">
        <span>預測結果</span>
        <Badge bg="success">模型推論</Badge>
      </div>
      <div className="prediction-price">{result.predicted_price}</div>
      <div className={positive ? "prediction-up" : "prediction-down"}>
        {positive ? "▲" : "▼"} {Math.abs(result.predicted_change_percent)}%
      </div>
      <dl>
        <div><dt>參考價格</dt><dd>{result.reference_price}</dd></div>
        <div><dt>方向準確率</dt><dd>{result.confidence == null ? "—" : `${Math.round(result.confidence * 100)}%`}</dd></div>
        <div><dt>目標日期</dt><dd>{result.target_date}</dd></div>
      </dl>
      <small>{result.message}</small>
    </div>
  );
}

export default PredictionPipeline;
