import React, { lazy, Suspense } from "react";
import { Route, Routes } from "react-router-dom";

import WatchList from "./WatchList";
import { GeneralContextProvider } from "./GeneralContext";

const Apps = lazy(() => import("./Apps"));
const Funds = lazy(() => import("./Funds"));
const Holdings = lazy(() => import("./Holdings"));
const Orders = lazy(() => import("./Orders"));
const Positions = lazy(() => import("./Positions"));
const Summary = lazy(() => import("./Summary"));
const FinSightAnalyst = lazy(() => import("../FinSightAnalyst"));

const Dashboard = ({ user }) => {
  return (
    <div className="dashboard-container">
      <GeneralContextProvider>
        <WatchList />
      </GeneralContextProvider>
      <div className="content">
        <Suspense fallback={<p role="status">Loading dashboard...</p>}>
          <Routes>
            <Route path="/" element={<Summary user={user} />} />
            <Route path="/orders" element={<Orders />} />
            <Route path="/holdings" element={<Holdings />} />
            <Route path="/positions" element={<Positions />} />
            <Route path="/funds" element={<Funds />} />
            <Route path="/apps" element={<Apps />} />
            <Route path="/finsight" element={<FinSightAnalyst user={user} />} />
          </Routes>
        </Suspense>
      </div>
    </div>
  );
};

export default Dashboard;
