//Modules
import React from "react";
import "bootstrap/dist/css/bootstrap.min.css";
import { BrowserRouter, Route, Routes, useNavigate } from "react-router-dom";
import { RequireToken } from "./Auth.jsx";
//UI
import ModelPipeline from "./UI/ModelPipeline.jsx";
import ModelPipelineTraining from "./UI/ModelPipelineTraining.jsx";
import DeploymentPipeline from "./UI/DeploymentPipeline.jsx";
import PredictionPipeline from "./UI/PredictionPipeline";
import Login from "./UI/Login";
import Signup from "./UI/Signup";
import Home from "./UI/Home";
import Profile from "./UI/Profile";
import Chat from "./UI/Chat";

function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route exact path="/" element={<Login />} />
        <Route
          exact
          path="/ModelPipeline"
          element={
            <RequireToken>
              <ModelPipeline />
            </RequireToken>
          }
        />
        <Route
          path="/ModelPipelineTraining"
          element={
            <RequireToken>
              <ModelPipelineTraining />
            </RequireToken>
          }
        />
        <Route
          exact
          path="/DeploymentPipeline"
          element={
            <RequireToken>
              <DeploymentPipeline />
            </RequireToken>
          }
        />
        <Route
          exact
          path="/PredictionPipeline"
          element={
            <RequireToken>
              <PredictionPipeline />
            </RequireToken>
          }
        />
        <Route
          exact
          path="/Home"
          element={
            <RequireToken>
              <Home />
            </RequireToken>
          }
        />
        <Route
          exact
          path="/Profile"
          element={
            <RequireToken>
              <Profile />
            </RequireToken>
          }
        />
        <Route
          exact
          path="/Signup"
          element={
            <RequireToken>
              <Signup />
            </RequireToken>
          }
        />
        <Route
          exact
          path="/Chat"
          element={
            <RequireToken>
              <Chat />
            </RequireToken>
          }
        />
      </Routes>
    </BrowserRouter>
  );
}

export default App;
