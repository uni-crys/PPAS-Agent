//Model
import Button from "react-bootstrap/Button";
import Modal from "react-bootstrap/Modal";
import TheNavbar from "./NavBar";
import Form from "react-bootstrap/Form";
//Styles
import "../Styles/DeploymentPipeline.css";

import { useState, useEffect } from "react";

const apiBaseUrl =
  process.env.REACT_APP_API_BASE_URL || "http://localhost:3000";

function DeploymentPipeline() {
  const [themodels, setThemodels] = useState([]);
  const [theOGmodels, setTheOGmodels] = useState([]);
  const [showarrNotes, setShowarrNotes] = useState([]);
  const [showarrHyperparameters, setShowarrHyperparameters] = useState([]);
  const [modelselector, setModelSelector] = useState("ALL");
  const [stockselector, setStockSelector] = useState("ALL");
  const [sortway, setSortway] = useState("date_lowhigh");
  // 定義 fetchData 函數
  const fetchData = async () => {
    try {
      // 获取数据
      let result = await fetch(`${apiBaseUrl}/deploymentpipeline/find`, {
        method: "GET",
        headers: {
          "Content-Type": "application/json",
        },
        redirect: "follow",
      });

      // 解析 JSON 格式的数据
      result = await result.json();
      // console.log(result);
      // 更新组件状态
      setThemodels(result);
      setTheOGmodels(result);
      // 初始化 showarrNotes 和 showarrHyperparameters
      let tmpshowarr = new Array(result.length).fill(false);
      setShowarrNotes(tmpshowarr);
      setShowarrHyperparameters(tmpshowarr);
    } catch (error) {
      console.error("Error fetching data:", error);
    }
  };
  // 在组件加载时自动获取数据
  useEffect(() => {
    fetchData();
  }, []); // 空数组表示只在组件加载时执行一次

  const handleCloseNots = (index) => {
    const newArray = [...showarrNotes];
    newArray[index] = false;
    setShowarrNotes(newArray);
  };

  const handleShowNotes = (index) => {
    const newArray = [...showarrNotes];
    newArray[index] = true;
    setShowarrNotes(newArray);
  };

  const handleCloseHyperparameters = (index) => {
    const newArray = [...showarrHyperparameters];
    newArray[index] = false;
    setShowarrHyperparameters(newArray);
  };

  const handleShowHyperparameters = (index) => {
    const newArray = [...showarrHyperparameters];
    newArray[index] = true;
    setShowarrHyperparameters(newArray);
  };

  const optModel = async (modelnumber, operation) => {
    let result = await fetch(`${apiBaseUrl}/deploymentpipeline/modify`, {
      method: "post",
      body: JSON.stringify({
        modelnumber: modelnumber,
        operation: operation,
      }),
      headers: {
        "Content-Type": "application/json",
      },
    });
    result = await result.json();
    // console.warn(result);
    if (result.status) {
      alert(result.operation + " Success");
      setModelSelector("ALL");
      setStockSelector("ALL");
      setSortway("date_lowhigh");
      fetchData();
    } else {
      // console.log(result);
      alert(result.operation + " Failed");
    }
  };

  const handleDeploy = (e) => {
    optModel(e.target.value, "Deploy");
  };

  const handleDelete = (e) => {
    optModel(e.target.value, "Delete");
  };

  const handleRemove = (e) => {
    optModel(e.target.value, "Remove");
  };

  const updateModels = (model, stock, sortWay) => {
    let filteredModels = [...theOGmodels];

    // 搜尋模型
    if (model !== "ALL") {
      filteredModels = filteredModels.filter((item) =>
        item.modelnumber.includes(model)
      );
    }

    // 搜尋股票
    if (stock !== "ALL") {
      filteredModels = filteredModels.filter((item) =>
        item.stock.includes(stock)
      );
    }

    // 排序模型
    if (sortWay === "date_highlow") {
      filteredModels.sort(
        (a, b) => new Date(a.trainingtime) - new Date(b.trainingtime)
      );
    } else if (sortWay === "date_lowhigh") {
      filteredModels.sort(
        (a, b) => new Date(b.trainingtime) - new Date(a.trainingtime)
      );
    } else if (sortWay === "acc_highlow") {
      filteredModels.sort(
        (a, b) => parseFloat(b.accuracy) - parseFloat(a.accuracy)
      );
    } else if (sortWay === "acc_lowhigh") {
      filteredModels.sort(
        (a, b) => parseFloat(a.accuracy) - parseFloat(b.accuracy)
      );
    } else if (sortWay === "mse_lowhigh") {
      filteredModels.sort((a, b) => parseFloat(a.mse) - parseFloat(b.mse));
    } else if (sortWay === "mse_highlow") {
      filteredModels.sort((a, b) => parseFloat(b.mse) - parseFloat(a.mse));
    }

    // 更新狀態以顯示過濾和排序後的模型
    setThemodels(filteredModels);
  };

  const handleSearchModel = (e) => {
    const modelselector = e.target.value;
    setModelSelector(modelselector);
    updateModels(modelselector, stockselector, sortway);
  };

  const handleSearchStock = (e) => {
    const stock = e.target.value;
    setStockSelector(stock);
    updateModels(modelselector, stock, sortway);
  };

  const handleSortWay = (e) => {
    const sortWay = e.target.value;
    setSortway(sortWay);
    updateModels(modelselector, stockselector, sortWay);
  };

  return (
    <div>
      <TheNavbar />
      <div className="DeploymentPipelineContainer">
        <div className="DeploymentPipeline-Selection">
          <h5>選擇搜尋模型種類：</h5>
          <Form.Select
            className="DeploymentPipeline-Selector"
            aria-label="Default select example"
            onChange={handleSearchModel}
            value={modelselector}
          >
            <option value="ALL">All models</option>
            <option value="TR">Transformer</option>
            <option value="NN">2-Layer Neural Network</option>
            <option value="LR">Linear Regression</option>
            <option value="AR">Arima</option>
          </Form.Select>
          <h5>選擇搜尋股票種類：</h5>
          <Form.Select
            className="DeploymentPipeline-Selector"
            aria-label="Default select example"
            onChange={handleSearchStock}
            value={stockselector}
          >
            <option value="ALL">All stocks</option>
            <option value="0050">0050</option>
            <option value="0052">0052</option>
            <option value="0056">0056</option>
            <option value="00632R">00632R</option>
            <option value="00679B">00679B</option>
            <option value="00878">00878</option>
          </Form.Select>
          <h5>選擇排序方式：</h5>
          <Form.Select
            className="DeploymentPipeline-Selector"
            aria-label="Default select example"
            onChange={handleSortWay}
            value={sortway}
          >
            <option value="date_highlow">訓練日期遠到近</option>
            <option value="date_lowhigh">訓練日期近到遠</option>
            <option value="acc_highlow">準確率高到低</option>
            <option value="acc_lowhigh">準確率低到高</option>
            <option value="mse_lowhigh">均方誤差低到高</option>
            <option value="mse_highlow">均方誤差高到低</option>
          </Form.Select>
        </div>
        <div className="DeploymentPipelineContainer-Inside">
          <div className="TheModelItem-Fake">
            <div className="TheModelItem-title TheModelItem-Words-Deploy">
              部署
            </div>
            <div className="TheModelItem-title TheModelItem-Words-Delete">
              刪除
            </div>
            <div className="TheModelItem-title TheModelItem-Words-Removed">
              下架部署
            </div>
            <div className="TheModelItem-title TheModelItem-Words-Model_No">
              模型編號
            </div>
            <div className="TheModelItem-title TheModelItem-Words-Training_Date">
              訓練日期
            </div>
            <div className="TheModelItem-title TheModelItem-Words-Accuracy">
              準確率
            </div>
            <div className="TheModelItem-title TheModelItem-Words-MSE">
              均方誤差
            </div>
            <div className="TheModelItem-title TheModelItem-Words-User">
              User
            </div>
            <div className="TheModelItem-title TheModelItem-Words-Stock">
              股票
            </div>
            <div className="TheModelItem-title TheModelItem-Words-Notes">
              筆記
            </div>
            <div className="TheModelItem-title TheModelItem-Words-Hyperparameters">
              超參數
            </div>
          </div>
          <div className="DeploymentPipelineItems">
            {themodels.map((item, index) => (
              <div key={index} className="TheModelItem">
                <Button
                  className="TheModelItem-Deploy"
                  variant="success"
                  disabled={item.deploy === "Yes"}
                  value={item.modelnumber}
                  onClick={handleDeploy}
                >
                  部署
                </Button>
                <Button
                  className="TheModelItem-Delete"
                  variant="danger"
                  value={item.modelnumber}
                  onClick={handleDelete}
                >
                  刪除
                </Button>
                <Button
                  className="TheModelItem-Removed"
                  variant="warning"
                  disabled={item.deploy === "No"}
                  value={item.modelnumber}
                  onClick={handleRemove}
                >
                  下架部署
                </Button>
                <div className="TheModelItem-Words">{item.modelnumber}</div>
                <div className="TheModelItem-Date">{item.trainingtime}</div>
                <div className="TheModelItem-Acc">{item.accuracy}</div>
                <div className="TheModelItem-Mse">{item.mse}</div>
                <div className="TheModelItem-User">{item.user}</div>
                <div className="TheModelItem-Stock">{item.stock}</div>
                <img
                  className="notes-icon"
                  src="./IMG/notes.png"
                  alt="Notes"
                  onClick={() => handleShowNotes(index)}
                />
                <img
                  className="inforamtion-icon"
                  src="./IMG/information.png"
                  alt="Information"
                  onClick={() => handleShowHyperparameters(index)}
                />
                <Modal
                  show={showarrNotes[index]}
                  onHide={() => handleCloseNots(index)}
                >
                  <Modal.Header closeButton>
                    <Modal.Title>筆記</Modal.Title>
                  </Modal.Header>
                  <Modal.Body>{item.note}</Modal.Body>
                  <Modal.Footer>
                    <Button
                      variant="secondary"
                      onClick={() => handleCloseNots(index)}
                    >
                      Close
                    </Button>
                  </Modal.Footer>
                </Modal>
                <Modal
                  show={showarrHyperparameters[index]}
                  onHide={() => handleCloseHyperparameters(index)}
                >
                  <Modal.Header closeButton>
                    <Modal.Title>超參數</Modal.Title>
                  </Modal.Header>
                  <Modal.Body>
                    <table>
                      <thead>
                        <tr>
                          <th>超参数名稱</th>
                          <th>初始值</th>
                        </tr>
                      </thead>
                      <tbody>
                        {Object.entries(item.hyperparameter).map(
                          ([key, value]) => (
                            <tr key={key}>
                              <td>{key}</td>
                              <td>{value}</td>
                            </tr>
                          )
                        )}
                      </tbody>
                    </table>
                  </Modal.Body>
                  <Modal.Footer>
                    <Button
                      variant="secondary"
                      onClick={() => handleCloseHyperparameters(index)}
                    >
                      Close
                    </Button>
                  </Modal.Footer>
                </Modal>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}

export default DeploymentPipeline;
