//Model
import Form from "react-bootstrap/Form";
import Button from "react-bootstrap/Button";
import { useState, useEffect } from "react";
import Modal from "react-bootstrap/Modal";
import InputGroup from "react-bootstrap/InputGroup";
import TheNavbar from "./NavBar";
import { useNavigate } from "react-router-dom";
import { fetchUser } from "../Auth.jsx";

//Styles
import "../Styles/ModelPipeline.css";

const apiBaseUrl =
  process.env.REACT_APP_API_BASE_URL || "http://localhost:3000";

function generateRandomNumber() {
  // 生成介於 0 到 1 之間的隨機數
  let randomNumber = Math.random();

  // 將隨機數限制為小數點後兩位
  randomNumber = Math.floor(randomNumber * 100) / 100;

  return randomNumber.toString();
}

function fake() {
  // 生成一个 0 到 1 之间的随机数
  const random = Math.random();

  // 如果随机数小于 0.5，返回 Yes，否则返回 No
  return random < 0.5 ? "Yes" : "No";
}

function ModelPipeline() {
  const [model, setModel] = useState("TR");
  const [starttime, setStartime] = useState(null);
  const [finishtime, setFinishtime] = useState(null);
  const [starttimeresult, setStartimeResult] = useState(null);
  const [finishtimeresult, setFinishtimeResult] = useState(null);
  const [thestocks, setThestocks] = useState({ stocks: [] });
  const [showarrResult, setShowarrResult] = useState(false);
  const [showSendingCondation, setshowSendingCondation] = useState(false);
  const [showSendingMessage, setshowSendingMessage] = useState(true);
  const [themodelnums, setTheModelnums] = useState({ modelnums: [] });
  const [thetrainingtime, setThetrainingtimes] = useState({ times: [] });
  const [note, setNote] = useState("");
  const [user, setUser] = useState("");
  const [minDate, setMinDate] = useState("2013-01-01");
  const [maxDate, setMaxDate] = useState("2024-01-01");
  const [trHyper, setTrHyper] = useState({
    num_layers: 6,
    d_model: 512,
    num_heads: 8,
    dff: 2048,
    dropout: 0.1,
    max_length: 10000,
    vocab_size: 32000,
    initializer_range: 0.02,
    learning_rate: 0.0001,
    batch_size: 64,
    warmup_steps: 4000,
  });
  const [arHyper, setArHyper] = useState({ p: 1, d: 1, q: 1 });
  const [nnHyper, setNnHyper] = useState({
    input_dim: 100,
    hidden_dim: 64,
    output_dim: 1,
    activation_function: "ReLU",
    initializer: "random",
    learning_rate: 0.001,
    batch_size: 32,
    num_epochs: 50,
  });
  const [finHyper, setFinHyper] = useState("");
  const navigate = useNavigate();
  const handleChangeModel = (event) => {
    setModel(event.target.value);
  };
  const handleChangeStarttime = (event) => {
    setStartimeResult(event.target.value);
    const date1 = new Date(event.target.value);
    setStartime(date1);
  };
  const handleChangeFinishtime = (event) => {
    setFinishtimeResult(event.target.value);
    const date2 = new Date(event.target.value);
    setFinishtime(date2);
  };
  const handleChangeSelectStocks = (event) => {
    const { value, checked } = event.target;
    const { stocks } = thestocks;
    // Case 1 : The user checks the box
    if (checked) {
      setThestocks({
        stocks: [...stocks, value],
      });
    }
    // Case 2  : The user unchecks the box
    else {
      setThestocks({
        stocks: stocks.filter((e) => e !== value),
      });
    }
  };
  const handleChangeHyperparameter = (event) => {
    if (model === "TR") {
      const { name, value } = event.target;
      setTrHyper((prevParams) => ({
        ...prevParams,
        [name]: value,
      }));
    } else if (model === "NN") {
      const { name, value } = event.target;
      setNnHyper((prevParams) => ({
        ...prevParams,
        [name]: value,
      }));
    } else if (model === "AR") {
      const { name, value } = event.target;
      setArHyper((prevParams) => ({
        ...prevParams,
        [name]: value,
      }));
    } else {
      // console.log("LR");
    }
  };
  const handleChangeNote = (event) => {
    setNote(event.target.value);
  };
  const checktime = async (event) => {
    const today = new Date();
    const year = today.getFullYear();
    const month = (today.getMonth() + 1).toString().padStart(2, "0");
    const day = today.getDate().toString().padStart(2, "0");
    const hours = today.getHours().toString().padStart(2, "0");
    const minutes = today.getMinutes().toString().padStart(2, "0");
    const newModelNums = [];
    const newTimes = [];
    for (let i = 0; i < thestocks.stocks.length; i++) {
      newModelNums.push(
        `${model}-${thestocks.stocks[i]}-${year}${month}${day}-${hours}${minutes}`
      );
      newTimes.push(`${year}/${month}/${day}`);
    }
    // 一次性将新的 modelnums 设置为状态
    setTheModelnums({
      modelnums: newModelNums,
    });
    setThetrainingtimes({
      times: newTimes,
    });
    if (starttime >= finishtime && starttime !== "" && finishtime !== "") {
      alert("請重新選擇時間");
      setStartime(null);
      setFinishtime(null);
      setFinishtimeResult(null);
      setStartimeResult(null);
    } else if (thestocks.stocks.length === 0) {
      alert("請選擇股票");
    } else {
      if (model === "TR") {
        setFinHyper(trHyper);
      } else if (model === "NN") {
        setFinHyper(nnHyper);
      } else if (model === "AR") {
        setFinHyper(arHyper);
      } else {
        setFinHyper("");
      }
      setShowarrResult(true);
    }
  };
  const handleClose = () => {
    setShowarrResult(false);
  };
  const handleCloseSendingCondation = () => {
    setshowSendingCondation(false);
  };
  const handleOnSubmit = async (e) => {
    const tmpstocks = thestocks.stocks;
    let result = await fetch(
      `${apiBaseUrl}/deploymentpipeline/modelpipeline/pushmodel`,
      {
        method: "post",
        body: JSON.stringify({
          user: user,
          modelnumber: themodelnums.modelnums[e],
          modeltype: model,
          trainingtime: thetrainingtime.times[e],
          starttime: starttimeresult,
          finishtime: finishtimeresult,
          stock: tmpstocks[e],
          hyperparameter: finHyper,
          note: note,
        }),
        headers: {
          "Content-Type": "application/json",
        },
      }
    );
    result = await result.json();
    console.warn(result);
    if (result) {
      if (result.status) {
        if (e === themodelnums.modelnums.length - 1) {
          setshowSendingMessage(false);
          navigate("/ModelPipelineTraining", {
            state: { modelnum: themodelnums.modelnums, hyper: finHyper },
          });
        }
      } else {
        alert("Please wait a few minutes before sending!");
        setshowSendingCondation(false);
      }
    }

    let resultfake = await fetch(`${apiBaseUrl}/deploymentpipeline/insert`, {
      method: "post",
      body: JSON.stringify({
        modelnumber: themodelnums.modelnums[e],
        lossgraph: "None",
        accuracygraph: "None",
        mse: generateRandomNumber(0, 1),
        accuracy: generateRandomNumber(0, 1),
        mse_list: [1, 2, 3],
        acc_list: [1, 2, 3],
        deploy: fake(),
      }),
      headers: {
        "Content-Type": "application/json",
      },
    });
    resultfake = await resultfake.json();
    console.warn(resultfake);
    if (resultfake) {
      if (resultfake.status) {
        if (e === themodelnums.modelnums.length - 1) {
          // alert("Data saved succesfully");
        }
      } else {
        // alert("Please wait a few minutes before sending!");
      }
    }
  };
  // 在需要的地方调用该函数，比如点击按钮时
  const handleClick = () => {
    // 重复调用 handleOnSubmit 函数
    setShowarrResult(false);
    setshowSendingCondation(true);
    for (let i = 0; i < themodelnums.modelnums.length; i++) {
      handleOnSubmit(i);
    }
  };

  const fetchETFtime = async () => {
    try {
      // 获取数据
      let result = await fetch(`${apiBaseUrl}/modelpipeline/getetftime`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        redirect: "follow",
      });

      // 解析 JSON 格式的数据
      result = await result.json();
      // console.log(result.start_time);
      // console.log(result.end_time);
      // 更新组件状态
      setMinDate(result.start_time);
      setMaxDate(result.end_time);
    } catch (error) {
      console.error("Error fetching data:", error);
    }
  };

  useEffect(() => {
    fetchETFtime();
    if (fetchUser()) {
      setUser(fetchUser());
    }
  }, [fetchUser()]);

  return (
    <div>
      <TheNavbar />
      <div className="ModelPipelineContainer">
        <div className="ModelPipelineInside-One-Contatiner">
          <div className="ModelPipelineInside-blockforrwd">
            <div className="ModelPipelineInside-Two-Contatiner">
              <div className="ModelPipeline-ModelEx theblock">
                <h3>模型解釋</h3>
                <div className="ModelPipeline-ModelEx-Container ">
                  <h5>Transformer</h5>
                  <p>特性: 捕捉複雜時間序列關係，適用於長期趨勢預測</p>
                  <p>適用場景: 長期股價預測，處理不同時間尺度的模式</p>
                  <p>複雜度: 較高，特別是處理長序列數據時</p>
                  <h5>2-Layer Neural Network</h5>
                  <p>特性: 建立簡單線性或非線性關係，適用於初步預測</p>
                  <p>適用場景: 簡單股價趨勢分析，快速原型設計</p>
                  <p>複雜度: 較低，訓練速度快</p>
                  <h5>Linear Regression</h5>
                  <p>特性: 建立股價與相關因素的線性關係，提供直觀分析</p>
                  <p>適用場景: 簡單線性關係分析，快速預測</p>
                  <p>複雜度: 較低，訓練速度快</p>
                  <h5>Arima</h5>
                  <p>特性: 捕捉趨勢和季節性，適用於短期預測</p>
                  <p>適用場景: 處理季節性股價數據，短期預測</p>
                  <p>複雜度: 較低，參數選擇和調優需經驗</p>
                </div>
              </div>
              <div className="ModelPipeline-DataEx theblock">
                <h3>資料設定解釋</h3>
                <div className="ModelPipeline-DataEx-Container">
                  <h5>資料時間的設定</h5>
                  <p>您可以根據訓練資料中的時間範圍，選擇訓練資料</p>
                  <h5>股票選擇</h5>
                  <p>選擇你想要訓練的股票，最多5隻股票</p>
                </div>
              </div>
            </div>
            <div className="ModelPipelineInside-Two-Contatiner">
              <div className="ModelPipeline-Model theblock">
                <h3>選擇模型</h3>
                <Form.Select
                  aria-label="Default select example"
                  onChange={handleChangeModel}
                >
                  <option value="TR">Transformer</option>
                  <option value="NN">2-Layer Neural Network</option>
                  <option value="LR">Linear Regression</option>
                  <option value="AR">Arima</option>
                </Form.Select>
              </div>
              <div className="ModelPipeline-StocksSettings theblock">
                <h3>訓練資料設定</h3>
                <div className="ModelPipeline-StocksSettings-TheContainer">
                  <div className="ModelPipeline-StocksSettings-time">
                    <h6>訓練資料時間</h6>
                    <div className="ModelPipeline-StocksSettings-timesettings">
                      <div>起始</div>
                      <Form.Control
                        type="date"
                        onChange={handleChangeStarttime}
                        min={minDate}
                        max={maxDate}
                      />
                      <div>結束</div>
                      <Form.Control
                        type="date"
                        onChange={handleChangeFinishtime}
                        min={minDate}
                        max={maxDate}
                      />
                    </div>
                  </div>
                  <div className="ModelPipeline-StocksSettings-stock">
                    <h6>股票</h6>
                    <div className="ModelPipeline-StocksSettings-form">
                      <Form>
                        <Form.Check
                          type="switch"
                          id="custom-switch"
                          label="0050"
                          value="0050"
                          onChange={handleChangeSelectStocks}
                        />
                        <Form.Check
                          type="switch"
                          id="custom-switch"
                          label="0052"
                          value="0052"
                          onChange={handleChangeSelectStocks}
                        />
                        <Form.Check
                          type="switch"
                          id="custom-switch"
                          label="0056"
                          value="0056"
                          onChange={handleChangeSelectStocks}
                        />
                        <Form.Check
                          type="switch"
                          id="custom-switch"
                          label="00632R"
                          value="00632R"
                          onChange={handleChangeSelectStocks}
                        />
                        <Form.Check
                          type="switch"
                          id="custom-switch"
                          label="00679B"
                          value="00679B"
                          onChange={handleChangeSelectStocks}
                        />
                        <Form.Check
                          type="switch"
                          id="custom-switch"
                          label="00878"
                          value="00878"
                          onChange={handleChangeSelectStocks}
                        />
                      </Form>
                    </div>
                  </div>
                </div>
              </div>
            </div>
          </div>
          <div className="ModelPipelineInside-blockforrwd">
            <div className="ModelPipeline-Hyperparameter theblock">
              <h3>模型輸入變數與超參數</h3>
              <div className="ModelPipeline-Hyperparameter-staticmodify">
                <h5 className="ModelPipeline-Hyperparameter-title">
                  輸入變數(不可變動)
                </h5>
                <h6>1.開盤價：當日(含)至前10日開盤價</h6>
                <h6>2.最高價：當日(含)至前10日最高價</h6>
                <h6>3.最低價：當日(含)至前10日最低價</h6>
                <h6>4.收盤價：當日(含)至前10日收盤價</h6>
                <h6>5.成交量：當日(含)至前10日成交量</h6>
              </div>
              <div className="ModelPipeline-Hyperparameter-staticmodify">
                <h5 className="ModelPipeline-Hyperparameter-title">
                  超參數(可變動)
                </h5>
                <div
                  className="ModelPipeline-Hyperparameter-settings"
                  style={
                    model === "TR" ? { display: "flex" } : { display: "none" }
                  }
                >
                  <div>
                    <InputGroup size="sm" className="mb-3">
                      <InputGroup.Text id="inputGroup-sizing-sm">
                        num_layers
                      </InputGroup.Text>
                      <Form.Control
                        aria-label="Small"
                        aria-describedby="inputGroup-sizing-sm"
                        name="num_layers"
                        value={trHyper.num_layers}
                        onChange={handleChangeHyperparameter}
                      />
                    </InputGroup>
                    <InputGroup size="sm" className="mb-3">
                      <InputGroup.Text id="inputGroup-sizing-sm">
                        d_model
                      </InputGroup.Text>
                      <Form.Control
                        aria-label="Small"
                        aria-describedby="inputGroup-sizing-sm"
                        name="d_model"
                        value={trHyper.d_model}
                        onChange={handleChangeHyperparameter}
                      />
                    </InputGroup>
                    <InputGroup size="sm" className="mb-3">
                      <InputGroup.Text id="inputGroup-sizing-sm">
                        num_heads
                      </InputGroup.Text>
                      <Form.Control
                        aria-label="Small"
                        aria-describedby="inputGroup-sizing-sm"
                        name="num_heads"
                        value={trHyper.num_heads}
                        onChange={handleChangeHyperparameter}
                      />
                    </InputGroup>
                    <InputGroup size="sm" className="mb-3">
                      <InputGroup.Text id="inputGroup-sizing-sm">
                        dff
                      </InputGroup.Text>
                      <Form.Control
                        aria-label="Small"
                        aria-describedby="inputGroup-sizing-sm"
                        name="dff"
                        value={trHyper.dff}
                        onChange={handleChangeHyperparameter}
                      />
                    </InputGroup>
                    <InputGroup size="sm" className="mb-3">
                      <InputGroup.Text id="inputGroup-sizing-sm">
                        dropout
                      </InputGroup.Text>
                      <Form.Control
                        aria-label="Small"
                        aria-describedby="inputGroup-sizing-sm"
                        name="dropout"
                        value={trHyper.dropout}
                        onChange={handleChangeHyperparameter}
                      />
                    </InputGroup>
                    <InputGroup size="sm" className="mb-3">
                      <InputGroup.Text id="inputGroup-sizing-sm">
                        max_length
                      </InputGroup.Text>
                      <Form.Control
                        aria-label="Small"
                        aria-describedby="inputGroup-sizing-sm"
                        name="max_length"
                        value={trHyper.max_length}
                        onChange={handleChangeHyperparameter}
                      />
                    </InputGroup>
                  </div>
                  <div>
                    <InputGroup size="sm" className="mb-3">
                      <InputGroup.Text id="inputGroup-sizing-sm">
                        vocab_size
                      </InputGroup.Text>
                      <Form.Control
                        aria-label="Small"
                        aria-describedby="inputGroup-sizing-sm"
                        name="vocab_size"
                        value={trHyper.vocab_size}
                        onChange={handleChangeHyperparameter}
                      />
                    </InputGroup>
                    <InputGroup size="sm" className="mb-3">
                      <InputGroup.Text id="inputGroup-sizing-sm">
                        initializer_range
                      </InputGroup.Text>
                      <Form.Control
                        aria-label="Small"
                        aria-describedby="inputGroup-sizing-sm"
                        name="initializer_range"
                        value={trHyper.initializer_range}
                        onChange={handleChangeHyperparameter}
                      />
                    </InputGroup>
                    <InputGroup size="sm" className="mb-3">
                      <InputGroup.Text id="inputGroup-sizing-sm">
                        learning_rate
                      </InputGroup.Text>
                      <Form.Control
                        aria-label="Small"
                        aria-describedby="inputGroup-sizing-sm"
                        name="learning_rate"
                        value={trHyper.learning_rate}
                        onChange={handleChangeHyperparameter}
                      />
                    </InputGroup>
                    <InputGroup size="sm" className="mb-3">
                      <InputGroup.Text id="inputGroup-sizing-sm">
                        batch_size
                      </InputGroup.Text>
                      <Form.Control
                        aria-label="Small"
                        aria-describedby="inputGroup-sizing-sm"
                        name="batch_size"
                        value={trHyper.batch_size}
                        onChange={handleChangeHyperparameter}
                      />
                    </InputGroup>
                    <InputGroup size="sm" className="mb-3">
                      <InputGroup.Text id="inputGroup-sizing-sm">
                        warmup_steps
                      </InputGroup.Text>
                      <Form.Control
                        aria-label="Small"
                        aria-describedby="inputGroup-sizing-sm"
                        name="warmup_steps"
                        value={trHyper.warmup_steps}
                        onChange={handleChangeHyperparameter}
                      />
                    </InputGroup>
                  </div>
                </div>
                <div
                  className="ModelPipeline-Hyperparameter-settings"
                  style={
                    model === "NN" ? { display: "flex" } : { display: "none" }
                  }
                >
                  <div>
                    <InputGroup size="sm" className="mb-3">
                      <InputGroup.Text id="inputGroup-sizing-sm">
                        input_dim
                      </InputGroup.Text>
                      <Form.Control
                        aria-label="Small"
                        aria-describedby="inputGroup-sizing-sm"
                        name="input_dim"
                        value={nnHyper.input_dim}
                        onChange={handleChangeHyperparameter}
                      />
                    </InputGroup>
                    <InputGroup size="sm" className="mb-3">
                      <InputGroup.Text id="inputGroup-sizing-sm">
                        hidden_dim
                      </InputGroup.Text>
                      <Form.Control
                        aria-label="Small"
                        aria-describedby="inputGroup-sizing-sm"
                        name="hidden_dim"
                        value={nnHyper.hidden_dim}
                        onChange={handleChangeHyperparameter}
                      />
                    </InputGroup>
                    <InputGroup size="sm" className="mb-3">
                      <InputGroup.Text id="inputGroup-sizing-sm">
                        output_dim
                      </InputGroup.Text>
                      <Form.Control
                        aria-label="Small"
                        aria-describedby="inputGroup-sizing-sm"
                        name="output_dim"
                        value={nnHyper.output_dim}
                        onChange={handleChangeHyperparameter}
                      />
                    </InputGroup>
                    <InputGroup size="sm" className="mb-3">
                      <InputGroup.Text id="inputGroup-sizing-sm">
                        initializer
                      </InputGroup.Text>
                      <Form.Control
                        aria-label="Small"
                        aria-describedby="inputGroup-sizing-sm"
                        name="initializer"
                        value={nnHyper.initializer}
                        onChange={handleChangeHyperparameter}
                      />
                    </InputGroup>
                    <InputGroup size="sm" className="mb-3">
                      <InputGroup.Text id="inputGroup-sizing-sm">
                        learning_rate
                      </InputGroup.Text>
                      <Form.Control
                        aria-label="Small"
                        aria-describedby="inputGroup-sizing-sm"
                        name="learning_rate"
                        value={nnHyper.learning_rate}
                        onChange={handleChangeHyperparameter}
                      />
                    </InputGroup>
                  </div>
                  <div>
                    <InputGroup size="sm" className="mb-3">
                      <InputGroup.Text id="inputGroup-sizing-sm">
                        batch_size
                      </InputGroup.Text>
                      <Form.Control
                        aria-label="Small"
                        aria-describedby="inputGroup-sizing-sm"
                        name="batch_size"
                        value={nnHyper.batch_size}
                        onChange={handleChangeHyperparameter}
                      />
                    </InputGroup>
                    <InputGroup size="sm" className="mb-3">
                      <InputGroup.Text id="inputGroup-sizing-sm">
                        num_epochs
                      </InputGroup.Text>
                      <Form.Control
                        aria-label="Small"
                        aria-describedby="inputGroup-sizing-sm"
                        name="num_epochs"
                        value={nnHyper.num_epochs}
                        onChange={handleChangeHyperparameter}
                      />
                    </InputGroup>
                    <div className="ModelPipeline-Hyperparameter-NN">
                      選擇激發函數
                    </div>
                    <Form.Select aria-label="Default select example">
                      <option value="ReLU">ReLU</option>
                      <option value="Sigmoid">Sigmoid</option>
                      <option value="tanh">tanh</option>
                    </Form.Select>
                  </div>
                </div>
                <div
                  className="ModelPipeline-Hyperparameter-settings"
                  style={
                    model === "LR" ? { display: "flex" } : { display: "none" }
                  }
                >
                  <h6>Linear Regression無超參數</h6>
                </div>
                <div
                  className="ModelPipeline-Hyperparameter-settings"
                  style={
                    model === "AR" ? { display: "flex" } : { display: "none" }
                  }
                >
                  <div>
                    <InputGroup size="sm" className="mb-3">
                      <InputGroup.Text id="inputGroup-sizing-sm">
                        p
                      </InputGroup.Text>
                      <Form.Control
                        aria-label="Small"
                        aria-describedby="inputGroup-sizing-sm"
                        name="p"
                        value={arHyper.p}
                        onChange={handleChangeHyperparameter}
                      />
                    </InputGroup>
                    <InputGroup size="sm" className="mb-3">
                      <InputGroup.Text id="inputGroup-sizing-sm">
                        d
                      </InputGroup.Text>
                      <Form.Control
                        aria-label="Small"
                        aria-describedby="inputGroup-sizing-sm"
                        name="d"
                        value={arHyper.d}
                        onChange={handleChangeHyperparameter}
                      />
                    </InputGroup>
                    <InputGroup size="sm" className="mb-3">
                      <InputGroup.Text id="inputGroup-sizing-sm">
                        q
                      </InputGroup.Text>
                      <Form.Control
                        aria-label="Small"
                        aria-describedby="inputGroup-sizing-sm"
                        name="q"
                        value={arHyper.q}
                        onChange={handleChangeHyperparameter}
                      />
                    </InputGroup>
                  </div>
                </div>
              </div>
            </div>
            <div className="ModelPipeline-HyperparameterEx theblock">
              <h3>超參數解釋</h3>
              <div
                className="ModelPipeline-HyperparameterEx-Container"
                style={
                  model === "TR" ? { display: "flex" } : { display: "none" }
                }
              >
                <div>
                  <h5>Transformer</h5>
                  <p>
                    1. num_layers：整數。Transformer
                    中的編碼器和解碼器堆疊的層數。
                  </p>
                  <p>
                    2.
                    d_model：整數。模型的維度大小，也是編碼器和解碼器中注意機制中
                    Q、K 和 V 向量的維度。
                  </p>
                  <p>3. num_heads：整數。多頭注意機制中的注意力頭數。</p>
                  <p>
                    4. dff：整數。前向網絡（Feed Forward
                    Network）中間層的維度大小。
                  </p>
                  <p>
                    5. dropout：為百分比，0-99。Dropout
                    機制在訓練過程中的保留概率。
                  </p>
                  <p>6. max_length：整數。輸入序列的最大長度。</p>
                  <p>
                    7.
                    vocab_size：整數。詞彙表的大小，用於編碼和解碼器中的嵌入層。
                  </p>
                  <p>8. initializer_range：權重初始化的範圍。</p>
                  <p>
                    9.
                    learning_rate：小數(小數點後三位)，0~0.010。模型訓練過程中的學習率。
                  </p>
                  <p>10. batch_size：整數。訓練過程中每個批次的樣本數量。</p>
                  <p>11. warmup_steps：整數。學習率線性增加的步驟數。</p>
                </div>
              </div>
              <div
                className="ModelPipeline-HyperparameterEx-Container"
                style={
                  model === "NN" ? { display: "flex" } : { display: "none" }
                }
              >
                <div>
                  <h5>2-Layer Neural Network</h5>
                  <p>
                    1. input_dim：整數。輸入層的維度大小，即輸入特徵的數量。
                  </p>
                  <p>
                    2.
                    hidden_dim：整數。隱藏層的維度大小，即隱藏層中神經元的數量。
                  </p>
                  <p>
                    3.
                    output_dim：整數。輸出層的維度大小，通常對應於預測結果的數量（如分類問題中的類別數量）。
                  </p>
                  <p>
                    4.
                    activation_function：下拉式選單。隱藏層中的激活函數，ReLU、sigmoid
                    或 tanh。
                  </p>
                  <p>
                    5.
                    initializer：整數。權重初始化方法，例如隨機初始化或者使用特定的初始化策略。
                  </p>
                  <p>
                    6.
                    learning_rate：小數(小數點後三位)，0~0.010。模型訓練過程中的學習率。
                  </p>
                  <p>7. batch_size：整數。訓練過程中每個批次的樣本數量。</p>
                  <p>8. num_epochs：整數。訓練過程中迭代的次數。</p>
                </div>
              </div>
              <div
                className="ModelPipeline-HyperparameterEx-Container"
                style={
                  model === "LR" ? { display: "flex" } : { display: "none" }
                }
              >
                <h5>Linear Regression無超參數</h5>
              </div>
              <div
                className="ModelPipeline-HyperparameterEx-Container"
                style={
                  model === "AR" ? { display: "flex" } : { display: "none" }
                }
              >
                <div>
                  <h5>Arima</h5>
                  <p>
                    1.
                    p：整數。自回歸（AR）項的階數，表示模型中使用的先前觀測值的數量。
                  </p>
                  <p>
                    2.
                    d：整數。整合（I）項的階數，表示進行差分以使數據平穩的次數。
                  </p>
                  <p>
                    3.
                    q：整數。移動平均（MA）項的階數，表示模型中使用的先前預測誤差的數量。
                  </p>
                </div>
              </div>
            </div>
          </div>
        </div>
        <div className="ModelPipelineNotes">
          <h3>註記</h3>
          <Form.Control
            type="text"
            className="ModelPipelineNotes-Input"
            placeholder="請在此填寫備忘錄!"
            onChange={handleChangeNote}
          />
        </div>
        <Button variant="warning" onClick={checktime}>
          開始訓練
        </Button>
        <Modal
          show={showarrResult}
          onHide={handleClose}
          backdrop="static"
          keyboard={false}
          size="lg"
          aria-labelledby="contained-modal-title-vcenter"
          centered
        >
          <Modal.Header closeButton>
            <Modal.Title id="contained-modal-title-vcenter">
              選擇結果
            </Modal.Title>
          </Modal.Header>
          <Modal.Body>
            <div className="ModelPipeline-Model-body">
              <div className="ModelPipeline-Model-block">
                <h4>模型編號：</h4>
                {themodelnums.modelnums.map((modelnum, index) => (
                  <h5 key={index}>{modelnum}</h5>
                ))}
                <h4>選擇的模型：{model}</h4>
                <h4>選擇的模股票：</h4>
                {thestocks.stocks.map((stock, index) => (
                  <h5 key={index}>{stock}</h5>
                ))}

                <h4>訓練資料起始時間：{starttimeresult}</h4>
                <h4>訓練資料結束時間：{finishtimeresult}</h4>
                <h4>輸入的變數：</h4>
                <h5>1.開盤價：當日(含)至前10日開盤價</h5>
                <h5>2.最高價：當日(含)至前10日最高價</h5>
                <h5>3.最低價：當日(含)至前10日最低價</h5>
                <h5>4.收盤價：當日(含)至前10日收盤價</h5>
                <h5>5.成交量：當日(含)至前10日成交量</h5>
              </div>
              <div className="ModelPipeline-Model-block">
                <h4>超參數</h4>
                <table>
                  <thead>
                    <tr>
                      <th>超参数名稱</th>
                      <th>初始值</th>
                    </tr>
                  </thead>
                  <tbody
                    style={
                      model === "TR" ? { display: "" } : { display: "none" }
                    }
                  >
                    {Object.entries(trHyper).map(([paramName, paramValue]) => (
                      <tr key={paramName}>
                        <td>{paramName}</td>
                        <td>{paramValue}</td>
                      </tr>
                    ))}
                  </tbody>
                  <tbody
                    style={
                      model === "NN" ? { display: "" } : { display: "none" }
                    }
                  >
                    {Object.entries(nnHyper).map(([paramName, paramValue]) => (
                      <tr key={paramName}>
                        <td>{paramName}</td>
                        <td>{paramValue}</td>
                      </tr>
                    ))}
                  </tbody>
                  <tbody
                    style={
                      model === "AR" ? { display: "" } : { display: "none" }
                    }
                  >
                    {Object.entries(arHyper).map(([paramName, paramValue]) => (
                      <tr key={paramName}>
                        <td>{paramName}</td>
                        <td>{paramValue}</td>
                      </tr>
                    ))}
                  </tbody>
                  <tbody
                    style={
                      model === "LR" ? { display: "" } : { display: "none" }
                    }
                  >
                    <tr>
                      <td>Linear Regression無超參數</td>
                    </tr>
                  </tbody>
                </table>
              </div>
            </div>
          </Modal.Body>
          <Modal.Footer>
            <Button onClick={handleClose}>Close</Button>
            <Button onClick={handleClick}>開始訓練</Button>
          </Modal.Footer>
        </Modal>
        <Modal
          show={showSendingCondation}
          onHide={handleCloseSendingCondation}
          backdrop="static"
          keyboard={false}
          size="lg"
          aria-labelledby="contained-modal-title-vcenter"
          centered
        >
          <Modal.Body>
            <div
              className="ModelPipelineInside-sending-condation"
              style={
                showSendingMessage === true
                  ? { display: "" }
                  : { display: "none" }
              }
            >
              <h3>傳輸資料中，請勿關閉網頁</h3>
              <img src="./IMG/loading.gif" alt="loading..." />
            </div>
            <div
              className="ModelPipelineInside-sending-condation"
              style={
                showSendingMessage === false
                  ? { display: "" }
                  : { display: "none" }
              }
            >
              <h3>Data saved succesfully</h3>
            </div>
          </Modal.Body>
        </Modal>
      </div>
    </div>
  );
}

export default ModelPipeline;
