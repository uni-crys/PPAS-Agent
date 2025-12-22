// Modules
import React from "react";
import "bootstrap/dist/css/bootstrap.min.css";
import Button from "react-bootstrap/Button";
import TheNavbar from "./NavBar";
import { useNavigate } from "react-router-dom"; // 匯入導航 Hook 
// Styles
import "../Styles/Home.css";

function Home() {
  const navigate = useNavigate(); // 初始化導航功能 

  return (
    <div>
      <TheNavbar />
      <div className="HomeContainer">
        <div className="HomeSelections">
          {/* 1. AI 投資助手按鈕：改用 onClick 跳轉 */}
          <Button
            onClick={() => navigate("/Chat")}
            className="HomeSelections-Button"
            variant="primary"
            style={{ backgroundColor: "#007bff", borderColor: "#007bff" }}
          >
            股價預測分析Agent
            <br /> PPAS Agent
          </Button>

          <Button
            onClick={() => navigate("/ModelPipeline")}
            className="HomeSelections-Button"
            variant="secondary"
          >
            模型訓練
            <br /> Model Pipeline
          </Button>

          <Button
            onClick={() => navigate("/DeploymentPipeline")}
            className="HomeSelections-Button"
            variant="secondary"
          >
            模型部署與刪除
            <br />
            Deployment Pipeline
          </Button>

          <Button
            onClick={() => navigate("/PredictionPipeline")}
            className="HomeSelections-Button"
            variant="secondary"
          >
            模型推論
            <br /> Inference Pipeline
          </Button>
        </div>

        <div className="HomeDescriptions">
          <h2>『說明』</h2>
          <h5 style={{ color: "#007bff", fontWeight: "bold" }}>
            股價預測分析Agent — 與AI 對話，獲取專業股價預測分析報告。
          </h5>
          <h4>價預測即服務旨在提供客製化的模型建立與部署模型進行價格預測</h4>
          <h4>完成價預測流程為以下三步驟</h4>
          <h5>
            1. 模型訓練：選擇適當的演算法、資料期長和超參數來訓練一個價預測模型
          </h5>
          <h5>2. 模型部署與刪除：部署、刪除和下架模型</h5>
          <h5>3. 模型推論：用訓練好的模型進行價預測</h5>
        </div>
      </div>
    </div>
  );
}

export default Home;
