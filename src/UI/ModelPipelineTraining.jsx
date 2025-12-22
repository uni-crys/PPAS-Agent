//Model
import Button from "react-bootstrap/Button";
import TheNavbar from "./NavBar";
import { useLocation } from "react-router-dom";
//Styles
import "../Styles/ModelPipelineTraining.css";
import { useState, useEffect } from "react";
import { useNavigate } from "react-router-dom";

function ModelPipelineTraining() {
  const location = useLocation();
  const navigate = useNavigate();
  const [hyper, setHyper] = useState([]);
  const [modelnums, setModelnums] = useState([]);
  const [theshows, setTheshows] = useState({ shows: [] });

  useEffect(() => {
    if (location.state === null) {
      navigate("/ModelPipeline");
    } else {
      if (location.state.hyper.length !== 0) {
        setHyper(location.state.hyper);
      }
      if (location.state.modelnum !== 0) {
        setModelnums(location.state.modelnum);
      }
    }
  }, [location, navigate]);

  const handleonclickModel = async (event) => {
    const index = event.target.value;
    const newShows = [];
    for (let i = 0; i < modelnums.length; i++) {
      if (i == index) {
        newShows[i] = 1;
      } else {
        newShows[i] = 0;
      }
    }
    setTheshows({ ...theshows, shows: newShows });
  };

  useEffect(() => {
    const showsArray = Array.from({ length: modelnums.length }, (_, index) =>
      index === 0 ? 1 : 0
    );
    setTheshows({ ...theshows, shows: showsArray });
  }, [modelnums]);

  return (
    <div>
      <TheNavbar />
      <div className="ModelPipelineTraining-blockforrwd">
        <div className="ModelPipelineTraining-select">
          {modelnums.map((modelnum, index) => (
            <Button
              key={index}
              className="ModelPipelineTraining-Model-theButton"
              variant="warning"
              value={index}
              onClick={handleonclickModel}
            >
              {modelnum}
            </Button>
          ))}
        </div>
        <div className="ModelPipelineTrainingContainer">
          {modelnums.map((modelnum, index) => (
            <div
              key={index}
              className="ModelPipelineTraining-Big"
              style={
                theshows.shows[index] === 1
                  ? { display: "flex" }
                  : { display: "none" }
              }
            >
              <div className="ModelPipelineTraining-One-Container">
                <div className="ModelPipelineTraining-Model-Hyperparameter theblock">
                  <h3>模型變數</h3>
                  <h6>1.開盤價：當日(含)至前14日開盤價</h6>
                  <h6>2.最高價：當日(含)至前14日最高價</h6>
                  <h6>3.最低價：當日(含)至前14日最低價</h6>
                  <h6>4.收盤價：當日(含)至前14日收盤價</h6>
                  <h6>5.成交量：當日(含)至前14日成交量</h6>
                  <h3>模型超參數</h3>
                  <table>
                    <thead>
                      <tr>
                        <th>超参数名稱</th>
                        <th>初始值</th>
                      </tr>
                    </thead>
                    <tbody>
                      {Object.entries(hyper).map(([key, value]) => (
                        <tr key={key}>
                          <td>{key}</td>
                          <td>{value}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
                <div className="ModelPipelineTraining-Model-Information theblock">
                  <h4>模型編號：{modelnum}</h4>
                  <div className="ModelPipelineTraining-Model-Information-inside">
                    <div className="ModelPipelineTraining-Model-Information-Loss theblock">
                      <h3>Model Loss</h3>
                    </div>
                    <div className="ModelPipelineTraining-Model-Information-Accuracy theblock">
                      <h3>Model Accuracy</h3>
                    </div>
                  </div>
                </div>
              </div>
              <div className="ModelPipelineTraining-Model-History theblock">
                <h3>Model History</h3>
              </div>
              <div className="ModelPipelineTraining-Model-Buttons">
                <Button
                  href="/ModelPipeline"
                  className="ModelPipelineTraining-Model-theButton"
                  variant="warning"
                >
                  重新訓練
                </Button>
                <Button
                  href="/DeploymentPipeline"
                  className="ModelPipelineTraining-Model-theButton"
                  variant="warning"
                >
                  部署上線
                </Button>
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}

export default ModelPipelineTraining;
