import api from "../services/api";
import { useFetch } from "../hooks/useFetch";
import PageStatus from "../components/common/PageStatus";
import Hero from "../components/dashboard/Hero";
import SummaryCards from "../components/dashboard/SummaryCards";
import WalletPreview from "../components/dashboard/WalletPreview";
import RecentTransactions from "../components/dashboard/RecentTransactions";
import "../styles/dashboard.css";

async function fetchDashboard() {
    const response = await api.get("/api/dashboard/");
    return response.data;
}

function Dashboard() {

    const { data: dashboard, error, reload } = useFetch(fetchDashboard);

    if (!dashboard) {
        return <PageStatus error={error} onRetry={reload} />;
    }

    return (
        <main className="dashboard">
            <Hero />
            <SummaryCards
                summary={dashboard.summary}
            />
            <div className="dashboard-grid">
                <WalletPreview
                    wallets={dashboard.wallets}
                />
                <RecentTransactions
                    transactions={dashboard.recent_transactions}
                    wallets={dashboard.wallets}
                />
            </div>
        </main>
    );
}

export default Dashboard;
