//Model
import Button from "react-bootstrap/Button";
import TheNavbar from "./NavBar";
import Form from "react-bootstrap/Form";
import { useState, useEffect } from "react";
//Styles
import "../Styles/PredictionPipeline.css";

const apiBaseUrl =
  process.env.REACT_APP_API_BASE_URL || "http://localhost:3000";

function PredictionPipeline() {
  const initialBlockState = {
    modeltype: "TR",
    stock: "0050",
    modelnumber: "",
    themodels: [],
    starttime: "2024-11-19",
  };

  const [blocks, setBlocks] = useState([initialBlockState]);

  const fetchData = async (index, modeltype, stock) => {
    let result = await fetch(`${apiBaseUrl}/predictionpipeline/find`, {
      method: "post",
      body: JSON.stringify({
        modeltype: modeltype,
        stock: stock,
      }),
      headers: {
        "Content-Type": "application/json",
      },
    });
    result = await result.json();
    console.warn(result);
    if (result) {
      setBlocks((prevBlocks) =>
        prevBlocks.map((block, i) => {
          if (i === index) {
            return {
              ...block,
              themodels:
                result.length === 0
                  ? [{ modelnumber: "沒有模型符合此條件" }]
                  : result,
            };
          }
          return block;
        })
      );
    }
  };

  useEffect(() => {
    fetchData(0, blocks[0].modeltype, blocks[0].stock);
  }, []); // 空数组表示只在组件加载时执行一次

  const handleChangeModel = (event, index) => {
    const { value } = event.target;
    setBlocks((prevBlocks) =>
      prevBlocks.map((block, i) => {
        if (i === index) {
          fetchData(index, value, block.stock);
          return { ...block, modeltype: value };
        }
        return block;
      })
    );
  };

  const handleChangeStock = (event, index) => {
    const { value } = event.target;
    setBlocks((prevBlocks) =>
      prevBlocks.map((block, i) => {
        if (i === index) {
          fetchData(index, block.modeltype, value);
          return { ...block, stock: value };
        }
        return block;
      })
    );
  };

  const handleChangeModelNumber = (event, index) => {
    const { value } = event.target;
    setBlocks((prevBlocks) =>
      prevBlocks.map((block, i) => {
        if (i === index) {
          return { ...block, modelnumber: value };
        }
        return block;
      })
    );
  };

  const handleChangeStarttime = (event, index) => {
    const { value } = event.target;
    setBlocks((prevBlocks) =>
      prevBlocks.map((block, i) => {
        if (i === index) {
          return { ...block, starttime: value };
        }
        return block;
      })
    );
  };

  const handleAddBlock = () => {
    if (blocks.length < 4) {
      setBlocks((prevBlocks) => [...prevBlocks, initialBlockState]);
    } else {
      alert("最多只能添加4个block");
    }
  };

  const handleRemoveBlock = () => {
    if (blocks.length > 1) {
      setBlocks((prevBlocks) => prevBlocks.slice(0, -1));
    } else {
      alert("最少需要一个block");
    }
  };

  return (
    <div>
      <TheNavbar />
      <div className="PredictionPipelineContainer">
        <div className="PredictionPipelineContainer-Outside ">
          <div className="PredictionPipelineContainer-description">
            <h5>
              模型推論可以幫助您同時進行四個已部署模型的價預測比較，
              <br />
              價預測結果可以幫助您對欲預測日期的價格提供參考，
              <br />
              推薦以同預測日期多個不同模型種類的價預測結果作為比較基準。
            </h5>
          </div>
          <div className="PredictionPipelineContainer-Button">
            <Button variant="outline-success" onClick={handleAddBlock}>
              新增
            </Button>
            <Button variant="outline-danger" onClick={handleRemoveBlock}>
              移除
            </Button>
          </div>
        </div>

        <div className="PredictionPipelineContainer-Inside">
          {blocks.map((block, index) => (
            <div
              className="PredictionPipelineContainer-Inferencing-Block"
              key={index}
            >
              <div className="PredictionPipelineContainer-Deployed-Model theblock">
                <h3>選擇模型種類：</h3>
                <Form.Select
                  aria-label="Default select example"
                  onChange={(e) => handleChangeModel(e, index)}
                  value={block.modeltype}
                >
                  <option value="TR">Transformer</option>
                  <option value="NN">2-Layer Neural Network</option>
                  <option value="LR">Linear Regression</option>
                  <option value="AR">Arima</option>
                </Form.Select>
              </div>
              <div className="PredictionPipelineContainer-Deployed-Model theblock">
                <h3>選擇模型股票：</h3>
                <Form.Select
                  aria-label="Default select example"
                  onChange={(e) => handleChangeStock(e, index)}
                  value={block.stock}
                >
                  <option value="0050">0050</option>
                  <option value="0052">0052</option>
                  <option value="0056">0056</option>
                  <option value="00632R">00632R</option>
                  <option value="00679B">00679B</option>
                  <option value="00878">00878</option>
                </Form.Select>
              </div>
              <div className="PredictionPipelineContainer-Deployed-Model theblock">
                <h3>選擇已部署模型：</h3>
                <Form.Select
                  aria-label="Default select example"
                  onChange={(e) => handleChangeModelNumber(e, index)}
                  value={block.modelnumber}
                >
                  {block.themodels.map((model, i) => (
                    <option key={i} value={model.modelnumber}>
                      {model.modelnumber}
                    </option>
                  ))}
                </Form.Select>
              </div>
              <div className="PredictionPipelineContainer-Deployed-Model theblock">
                <h3>選擇預測日期：</h3>
                <Form.Control
                  type="date"
                  onChange={(e) => handleChangeStarttime(e, index)}
                  value={block.starttime}
                />
              </div>
              <Button
                className="PredictionPipelineContainer-Inferencing-theButton"
                variant="warning"
              >
                預測
              </Button>
              <div className="PredictionPipelineContainer-Result theblock">
                <h4>結果：</h4>
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}

export default PredictionPipeline;
