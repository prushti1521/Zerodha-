import React from "react";

function Footer() {
  const dashboardUrl = process.env.REACT_APP_DASHBOARD_URL || "http://127.0.0.1:3001";
  return (
    <footer style={{ backgroundColor: "rgb(250, 250, 250)" }}>
      <div className="container border-top mt-5">
        <div className="row mt-5">
          <div className="col-md-4 mb-4">
            <h5 className="fw-bold text-primary">FinSight AI</h5>
            <p className="text-muted" style={{ fontSize: "14px" }}>
              Unified Demo Trading, PostgreSQL Financial Data Warehouse, BI Reporting,
              Machine Learning &amp; Grounded AI Analyst Platform.
            </p>
          </div>
          <div className="col-md-4 mb-4">
            <p className="fw-semibold">Platform</p>
            <a href={dashboardUrl}>Trading Dashboard</a>
            <br />
            <a href={`${dashboardUrl}/finsight`}>FinSight AI Analytics</a>
            <br />
            <a href="/about">About</a>
            <br />
            <a href="/product">Products</a>
          </div>
          <div className="col-md-4 mb-4">
            <p className="fw-semibold">Account</p>
            <a href="/signup">Open a demo account</a>
            <br />
            <a href="/signin">Sign in</a>
            <br />
            <a href="/pricing">Pricing</a>
            <br />
            <a href="/support">Support</a>
          </div>
        </div>
        <div className="mt-3 pb-4 text-muted" style={{ fontSize: "13px" }}>
          <p>
            &copy; 2026 FinSight AI. Educational &amp; portfolio project only. All trading balances,
            orders, and analytics datasets are simulated/synthetic. Not affiliated with any brokerage
            or financial institution.
          </p>
        </div>
      </div>
    </footer>
  );
}

export default Footer;
