// Modules
import React from "react";
import "bootstrap/dist/css/bootstrap.min.css";
import TheNavbar from "./NavBar";
import { useNavigate } from "react-router-dom";
// Styles
import "../Styles/Home.css";

function Home() {
  const navigate = useNavigate();
  const workflows = [
    {
      step: "01",
      title: "建立訓練",
      text: "選擇 LR、ARIMA、NN 或 Transformer，設定資料區間與超參數。",
      action: "開始訓練",
      path: "/ModelPipeline",
      tone: "violet",
    },
    {
      step: "02",
      title: "管理模型",
      text: "檢視評估指標與 artifact 狀態，部署、下架或刪除模型。",
      action: "前往管理",
      path: "/DeploymentPipeline",
      tone: "cyan",
    },
    {
      step: "03",
      title: "執行預測",
      text: "使用已上線模型預測未來股價，並排比較不同模型結果。",
      action: "開始預測",
      path: "/PredictionPipeline",
      tone: "amber",
    },
  ];

  return (
    <div className="app-shell">
      <TheNavbar />
      <main className="home-page">
        <section className="home-hero">
          <div className="hero-copy">
            <span className="hero-kicker"><i /> MODEL OPERATIONS PLATFORM</span>
            <h1>把市場資料，轉化成<br /><em>可部署的預測模型</em></h1>
            <p>從資料、訓練、評估到股價預測，在同一個工作台完成整個機器學習流程。</p>
            <div className="hero-actions">
              <button className="btn-primary-app" onClick={() => navigate("/ModelPipeline")}>
                建立第一個模型 <span>→</span>
              </button>
              <button className="btn-ghost-app" onClick={() => navigate("/Chat")}>
                詢問 PPAS Agent
              </button>
            </div>
          </div>
          <div className="hero-visual" aria-label="系統狀態">
            <div className="market-card">
              <div className="market-card-head">
                <div><small>TAIEX ETF</small><strong>0050</strong></div>
                <span className="live-pill"><i /> LIVE DATA</span>
              </div>
              <div className="mini-chart">
                {[28, 40, 34, 56, 48, 70, 64, 82, 74, 92, 86, 110].map((height, index) => (
                  <span key={index} style={{ height }} />
                ))}
              </div>
              <div className="market-stats">
                <div><small>資料狀態</small><strong>已同步</strong></div>
                <div><small>可用模型</small><strong>4 種</strong></div>
                <div><small>資料來源</small><strong>Atlas</strong></div>
              </div>
            </div>
            <div className="floating-status">✓ Pipeline ready</div>
          </div>
        </section>

        <section className="workflow-section">
          <div className="section-heading">
            <div><span>WORKFLOW</span><h2>三步驟完成預測流程</h2></div>
            <p>每個階段的狀態、指標與產出都會被保存，方便持續比較與迭代。</p>
          </div>
          <div className="workflow-grid">
            {workflows.map((item) => (
              <article className={`workflow-card ${item.tone}`} key={item.step}>
                <div className="workflow-number">{item.step}</div>
                <h3>{item.title}</h3>
                <p>{item.text}</p>
                <button onClick={() => navigate(item.path)}>{item.action} <span>↗</span></button>
              </article>
            ))}
          </div>
        </section>

        <section className="agent-banner">
          <div className="agent-orb">AI</div>
          <div><span>PPAS AGENT</span><h3>不知道該選哪個模型？</h3><p>讓 AI 根據你的標的與預測需求，協助解讀模型結果。</p></div>
          <button onClick={() => navigate("/Chat")}>開始對話 →</button>
        </section>
      </main>
    </div>
  );
}

export default Home;
