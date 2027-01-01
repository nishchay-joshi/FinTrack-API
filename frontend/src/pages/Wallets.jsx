import { useState } from "react";
import api, { getErrorMessage } from "../services/api";
import { useFetch } from "../hooks/useFetch";
import PageStatus from "../components/common/PageStatus";
import WalletList from "../components/wallets/WalletList";
import WalletModal from "../components/modals/WalletModal";
import "../styles/wallets.css";

async function fetchWallets() {
    const response = await api.get("/api/wallet/");
    return response.data;
}

function Wallets(){

    const { data: wallets, error, reload } = useFetch(fetchWallets);
    const [isModalOpen, setIsModalOpen] = useState(false);
    const [selectedWallet, setSelectedWallet] = useState(null);

    async function handleDelete(wallet) {

        const confirmed = window.confirm(
            `Delete "${wallet.name}"?\n\nThis action cannot be undone.`
        );

        if (!confirmed) {
            return;
        }

        try {
            await api.delete(`/api/wallet/${wallet.id}`);
            reload();
        } catch (error) {
            console.error(error);
            alert(getErrorMessage(error));
        }
    }

    return(
        <div className="wallets-page">
            <div className="wallets-header">
                <div>
                    <h1>My Wallets</h1>
                    <p>All your money, in one place.</p>
                </div>
                <button className="add-wallet-button"
                    onClick={() => {
                        setSelectedWallet(null);
                        setIsModalOpen(true);
                    }}
                >
                    + Add Wallet
                </button>
            </div>
            {!wallets || error ? (
                <PageStatus error={error} onRetry={reload} />
            ) : (
                <WalletList
                    wallets={wallets}
                    onEdit={(wallet) => {
                        setSelectedWallet(wallet);
                        setIsModalOpen(true);
                    }}
                    onDelete={handleDelete}
                />
            )}
            {isModalOpen && (
                <WalletModal
                    wallet={selectedWallet}
                    onClose={() => setIsModalOpen(false)}
                    onSuccess={reload}
                />
            )}
        </div>
    );
}

export default Wallets;