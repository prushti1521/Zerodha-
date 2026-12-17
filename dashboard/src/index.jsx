import React, { lazy, Suspense } from "react";
import ReactDOM from "react-dom/client";
import { BrowserRouter, Route, Routes } from "react-router-dom";
import "./index.css";

const FinSightAnalyst = lazy(() => import("./FinSightAnalyst"));
const Home = lazy(() => import("./components/Home"));

const root = ReactDOM.createRoot(document.getElementById("root"));

root.render(
  <React.StrictMode>
    <BrowserRouter>
      <Suspense fallback={<p role="status">Loading FinSight AI...</p>}>
        <Routes>
          <Route path="/analyst" element={<FinSightAnalyst />} />
          <Route path="/*" element={<Home />} />
        </Routes>
      </Suspense>
    </BrowserRouter>
  </React.StrictMode>
);
